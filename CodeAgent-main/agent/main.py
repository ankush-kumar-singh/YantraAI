# main.py
import asyncio, base64, mimetypes, os, threading, uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi              import FastAPI, HTTPException
from fastapi.responses    import HTMLResponse, FileResponse
from pydantic             import BaseModel
from typing               import List, Optional
from dotenv               import load_dotenv

load_dotenv()

from . import config, logger, runctx
from .llm     import call_llm, SYSTEM_PROMPT
from .tools   import execute
from .history import strip, sweep, fit
from .compact import needed, compact

# python's mimetypes module doesn't reliably know these on every platform —
# register them explicitly so downloads get a correct Content-Type.
mimetypes.add_type("application/pdf", ".pdf")
mimetypes.add_type(
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".docx"
)
mimetypes.add_type(
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx"
)

app = FastAPI(title="Coding Agent")

WORKSPACE_ROOT = Path(config.WORKSPACE_ROOT).resolve()
OUTPUT_ROOT    = Path(config.OUTPUT_ROOT).resolve()
WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

# In-memory run registry. Keyed by run_id. Good enough for a single-process
# testing/dev server; not meant to survive a restart.
RUNS: dict = {}
RUNS_LOCK = threading.Lock()


# ── Request / Response models ─────────────────────────────────────────────────

class InputDoc(BaseModel):
    document_name: str
    base64_data:   str

class RunRequest(BaseModel):
    query:     str
    context:   Optional[str]          = None
    documents: Optional[List[InputDoc]] = []


# ── Helpers ─────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def encode(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _new_run(query: str) -> str:
    run_id = uuid.uuid4().hex[:12]
    with RUNS_LOCK:
        RUNS[run_id] = {
            "run_id":     run_id,
            "status":     "queued",   # queued | running | done | error | stopped
            "query":      query,
            "events":     [],
            "response":   None,
            "documents":  [],
            "error":      False,
            "stop":       False,
            "created_at": _now(),
        }
    return run_id


def _push_event(run_id: str, **event) -> None:
    event["ts"] = _now()
    with RUNS_LOCK:
        run = RUNS.get(run_id)
        if run is not None:
            run["events"].append(event)
            if len(run["events"]) > 500:      # keep the log bounded
                run["events"] = run["events"][-500:]


def _should_stop(run_id: str) -> bool:
    with RUNS_LOCK:
        run = RUNS.get(run_id)
        return bool(run and run["stop"])


def _prepare_run_dir(run_id: str, documents) -> Path:
    """Every run gets its own folder under WORKSPACE_ROOT, named by run_id.
    Folders are never reused or wiped — each run keeps its own history."""
    run_dir = WORKSPACE_ROOT / run_id
    for folder in ["input", "code", "output"]:
        (run_dir / folder).mkdir(parents=True, exist_ok=True)
    for doc in (documents or []):
        data = base64.b64decode(doc.base64_data)
        with open(run_dir / "input" / doc.document_name, "wb") as f:
            f.write(data)
    return run_dir


def collect_outputs(run_dir: Path, file_list: list) -> list:
    """Find files the agent created inside this run's workspace and return them
    as base64 documents."""
    docs = []
    search_dirs = [run_dir / "code", run_dir / "output"]
    for name in file_list:
        found = None
        direct = Path(name)
        if direct.is_absolute() and direct.exists():
            found = direct
        else:
            for d in search_dirs:
                candidate = d / os.path.basename(name)
                if candidate.exists():
                    found = candidate
                    break
        if found:
            docs.append({"document_name": found.name, "base64_data": encode(str(found))})
        else:
            logger.error("file_not_found", {"file": name})
    return docs


def persist_outputs(run_id: str, docs: list) -> None:
    """Copy final output files OUT of the scratch workspace into OUTPUT_ROOT —
    a separate, persistent folder that nothing ever wipes. This is where
    finished results live once a run completes."""
    if not docs:
        return
    dest_dir = OUTPUT_ROOT / run_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    for doc in docs:
        with open(dest_dir / doc["document_name"], "wb") as f:
            f.write(base64.b64decode(doc["base64_data"]))


# ── The agent loop ────────────────────────────────────────────────────────────

def run_agent(run_id: str, run_dir: Path, task: str, context: str) -> tuple[str, list]:
    """Core loop. Reports progress via _push_event() and checks _should_stop()
    so a run can be watched and cancelled from the status/stop endpoints.
    Returns (summary_text, list_of_file_paths)."""
    runctx.set_workspace(run_dir)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    user_content = f"TASK: {task}"
    if context:
        user_content += f"\n\nCONTEXT:\n{context}"
    user_content += (
        f"\n\nWorkspace root: {run_dir} — every path below is already relative "
        "to it, so use code/<file>, output/<file>, input/<file>. Never prefix "
        "a path with 'workspace/'."
    )
    messages.append({"role": "user", "content": user_content})

    created_files = []
    summary       = "Task complete."

    for iteration in range(config.MAX_ITERATIONS):
        if _should_stop(run_id):
            summary = "Stopped by user."
            _push_event(run_id, type="stopped", iteration=iteration + 1)
            return summary, created_files

        logger.log("iteration", {"n": iteration+1})
        _push_event(run_id, type="iteration", n=iteration + 1)

        # Drop old tool output if we are still over budget (last resort)
        fit(messages)

        _push_event(run_id, type="llm_call")
        try:
            message, usage = call_llm(messages)
        except TimeoutError as e:
            logger.error("loop_timeout", {"iteration": iteration+1})
            _push_event(run_id, type="error", detail=str(e))
            return str(e), created_files
        except Exception as e:
            logger.error("loop_error", {"iteration": iteration+1, "error": str(e)})
            _push_event(run_id, type="error", detail=str(e))
            return f"LLM error: {e}", created_files

        messages.append(message)

        # Compact if needed — same logic as neural-code
        if needed(usage):
            messages = compact(messages)
            _push_event(run_id, type="compacted")

        # If the model sent text with no tool calls — it is done
        if not message.get("tool_calls"):
            summary = message.get("content") or "Done."
            _push_event(run_id, type="message", detail=summary[:300])
            break

        # Run each tool call
        for tool_call in message["tool_calls"]:
            name = tool_call["function"]["name"]
            _push_event(run_id, type="tool_call", tool=name)

            args, result = execute(tool_call)
            ok = "Error" not in str(result)
            logger.log("tool_result", {"tool": name, "ok": ok})
            _push_event(run_id, type="tool_result", tool=name, ok=ok, detail=str(result)[:200])

            messages.append({
                "role":         "tool",
                "tool_call_id": tool_call["id"],
                "content":      result,
            })

            # Track files the agent wrote
            if name in ("write_file", "gen_doc"):
                path = args.get("path") or result   # gen_doc returns the path
                if path and not str(path).startswith("Error"):
                    created_files.append(path)

            if _should_stop(run_id):
                summary = "Stopped by user."
                _push_event(run_id, type="stopped", iteration=iteration + 1)
                return summary, created_files

        # After each full turn: shrink old tool output (same as neural-code strip)
        strip(messages)
        sweep()  # delete temp spill files from this turn

    else:
        logger.error("max_iterations", {"max": config.MAX_ITERATIONS})
        summary = f"Reached max iterations ({config.MAX_ITERATIONS}). Partial result."
        _push_event(run_id, type="max_iterations")

    return summary, created_files


# ── Shared execution used by both /run and /jobs ─────────────────────────────

def _execute(run_id: str, req: "RunRequest") -> None:
    with RUNS_LOCK:
        RUNS[run_id]["status"] = "running"
    logger.log("request_start", {"query": req.query[:100], "run_id": run_id})

    run_dir = _prepare_run_dir(run_id, req.documents)

    context = req.context or ""
    if req.documents:
        names = [d.document_name for d in req.documents]
        context += (
            f"\n\nInput files saved to input/: {', '.join(names)}. "
            "These are plain extracted text saved under their original filename — "
            "even one named '*.pdf' or '*.docx' is already-extracted text, not the "
            "original binary file. Read them with read_file like any text file; "
            "don't try to parse them as PDF/DOCX binaries."
        )

    try:
        summary, files = run_agent(run_id, run_dir, req.query, context)
        docs = collect_outputs(run_dir, files)
        persist_outputs(run_id, docs)
        for d in docs:
            d["download_url"] = f"/files/{run_id}/{d['document_name']}"
        with RUNS_LOCK:
            run = RUNS[run_id]
            run["response"]  = summary
            run["documents"] = docs
            run["error"]     = False
            run["status"]    = "stopped" if summary == "Stopped by user." else "done"
        logger.log("request_done", {"files": len(docs), "error": False, "run_id": run_id})
    except Exception as e:
        logger.error("request_exception", {"error": str(e), "run_id": run_id})
        with RUNS_LOCK:
            run = RUNS[run_id]
            run["response"] = str(e)
            run["error"]    = True
            run["status"]   = "error"


# ── POST /run — synchronous contract, for a calling agent ───────────────────

@app.post("/run")
@app.post("/")
async def run(req: RunRequest):
    """Blocks until the task is done and returns the final result — the
    original single request-in/response-out contract, for a central agent.
    Registered at both / and /run so a caller pointed at the bare root still
    works — GET / still serves the web UI below, only POST is aliased here.
    Response is trimmed to exactly {error, response, documents[document_name,
    base64_data]} — no internal fields (run_id, events, download_url, etc.)."""
    run_id = _new_run(req.query)
    await asyncio.to_thread(_execute, run_id, req)
    result = RUNS[run_id]
    docs = [
        {"document_name": d["document_name"], "base64_data": d["base64_data"]}
        for d in result["documents"]
    ]
    return {"error": result["error"], "response": result["response"], "documents": docs}


# ── POST /jobs, GET /jobs/{id}, POST /jobs/{id}/stop — async contract, for the UI ─

@app.post("/jobs")
async def create_job(req: RunRequest):
    """Starts the task in the background and returns immediately. Poll
    GET /jobs/{run_id} for live progress; POST /jobs/{run_id}/stop to cancel."""
    run_id = _new_run(req.query)
    asyncio.create_task(asyncio.to_thread(_execute, run_id, req))
    return {"run_id": run_id}


@app.get("/jobs/{run_id}")
async def job_status(run_id: str):
    with RUNS_LOCK:
        run = RUNS.get(run_id)
        if run is None:
            raise HTTPException(404, "Unknown run_id")
        return dict(run)


@app.post("/jobs/{run_id}/stop")
async def stop_job(run_id: str):
    with RUNS_LOCK:
        run = RUNS.get(run_id)
        if run is None:
            raise HTTPException(404, "Unknown run_id")
        run["stop"] = True
    _push_event(run_id, type="stop_requested")
    return {"ok": True}


@app.get("/files/{run_id}/{filename}")
async def get_file(run_id: str, filename: str):
    """
    Serves a finished output file directly as raw bytes with the correct
    Content-Type — used by the web UI's download links, and usable directly
    with curl/wget. This bypasses base64 entirely, which the JSON documents[]
    field still carries for programmatic /run and /jobs callers.
    """
    safe_name = os.path.basename(filename)          # no path traversal
    path = OUTPUT_ROOT / run_id / safe_name
    if not path.is_file():
        raise HTTPException(404, "File not found")
    media_type = mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
    return FileResponse(str(path), media_type=media_type, filename=safe_name)


# ── GET / — simple web UI for interactive testing ─────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def ui():
    return """<!DOCTYPE html><html><head>
<meta charset="utf-8"><title>Coding Agent</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:system-ui,sans-serif;background:#0d1117;color:#e6edf3;
       display:flex;flex-direction:column;height:100vh}
  header{padding:16px 24px;border-bottom:1px solid #21262d;
         font-size:14px;color:#7d8590}
  main{flex:1;overflow-y:auto;padding:24px;display:flex;flex-direction:column;gap:16px}
  .card{background:#161b22;border:1px solid #21262d;border-radius:8px;padding:20px}
  label{font-size:12px;color:#7d8590;display:block;margin-bottom:6px}
  textarea,input{width:100%;background:#0d1117;border:1px solid #30363d;border-radius:6px;
                 color:#e6edf3;padding:8px 12px;font-size:14px;font-family:inherit}
  textarea{resize:vertical;min-height:80px}
  .row{display:flex;align-items:center;gap:10px;margin-top:12px}
  button{background:#1f6feb;color:#fff;border:none;border-radius:6px;
         padding:10px 20px;font-size:14px;cursor:pointer}
  button:hover{background:#388bfd}
  button:disabled{background:#21262d;color:#7d8590;cursor:not-allowed}
  #stopBtn{background:#da3633;display:none}
  #stopBtn:hover{background:#f85149}
  #result{display:none}
  #response{white-space:pre-wrap;font-size:13px;font-family:monospace}
  #log{white-space:pre-wrap;font-size:12px;font-family:monospace;color:#7d8590;
       max-height:220px;overflow-y:auto;background:#0d1117;border:1px solid #21262d;
       border-radius:6px;padding:10px;margin-top:12px}
  .file-item{display:flex;align-items:center;gap:10px;padding:8px 0;
             border-bottom:1px solid #21262d;font-size:13px}
  .file-item:last-child{border:none}
  .dl{background:#21262d;border:none;border-radius:4px;padding:4px 10px;
      color:#58a6ff;cursor:pointer;font-size:12px;text-decoration:none}
  .error-box{background:#2d1b1b;border:1px solid #f85149;border-radius:6px;
             padding:12px;color:#f85149;font-size:13px}
  .spinner{display:none;color:#7d8590;font-size:13px}
  .pill{display:inline-block;padding:2px 10px;border-radius:12px;font-size:12px}
  .pill-queued,.pill-running{background:#9e6a03;color:#fff}
  .pill-done{background:#238636;color:#fff}
  .pill-error{background:#da3633;color:#fff}
  .pill-stopped{background:#6e7681;color:#fff}
</style></head><body>
<header>⚡ Coding Agent</header>
<main>
  <div class="card">
    <label>Task</label>
    <textarea id="task" rows="3" placeholder="Write a Flask REST API with user CRUD endpoints"></textarea>
    <label style="margin-top:14px">Context (optional)</label>
    <textarea id="ctx" rows="3" placeholder="Any extra detail, data, or instructions"></textarea>
    <label style="margin-top:14px">Input files (optional)</label>
    <input type="file" id="files" multiple>
    <div class="row">
      <button id="btn" onclick="run()">Run</button>
      <button id="stopBtn" onclick="stopRun()">Stop</button>
      <span id="statusPill" class="pill" style="display:none"></span>
      <div class="spinner" id="spin">⏳ Agent working...</div>
    </div>
    <div id="log"></div>
  </div>
  <div class="card" id="result">
    <div id="error-box" class="error-box" style="display:none"></div>
    <label>Response</label>
    <div id="response"></div>
    <div id="file-list" style="margin-top:16px"></div>
  </div>
</main>
<script>
let currentRunId = null;
let pollTimer = null;

async function toBase64(file) {
  return new Promise(r => {
    const reader = new FileReader();
    reader.onload = e => r(e.target.result.split(",")[1]);
    reader.readAsDataURL(file);
  });
}

function setStatus(status) {
  const el = document.getElementById("statusPill");
  el.style.display = "inline-block";
  el.textContent = status;
  el.className = "pill pill-" + status;
}

function renderLog(events) {
  const log = document.getElementById("log");
  log.textContent = (events || []).map(ev => {
    if (ev.type === "iteration")      return `#${ev.n}  thinking...`;
    if (ev.type === "llm_call")       return `    calling model...`;
    if (ev.type === "tool_call")      return `    → tool: ${ev.tool}`;
    if (ev.type === "tool_result")    return `    ✓ ${ev.tool} ${ev.ok ? "ok" : "error"}`;
    if (ev.type === "message")        return `    done: ${ev.detail}`;
    if (ev.type === "compacted")      return `    (context compacted)`;
    if (ev.type === "stop_requested") return `    stop requested...`;
    if (ev.type === "stopped")        return `    stopped by user`;
    if (ev.type === "error")          return `    ERROR: ${ev.detail}`;
    if (ev.type === "max_iterations") return `    reached max iterations`;
    return JSON.stringify(ev);
  }).join("\\n");
  log.scrollTop = log.scrollHeight;
}

async function run() {
  const task = document.getElementById("task").value.trim();
  if (!task) return alert("Task is required");

  const btn     = document.getElementById("btn");
  const stopBtn = document.getElementById("stopBtn");
  const spin    = document.getElementById("spin");
  btn.disabled = true; spin.style.display = "block";
  document.getElementById("result").style.display = "none";
  document.getElementById("log").textContent = "";
  setStatus("queued");

  const fileInputs = document.getElementById("files").files;
  const docs = [];
  for (const f of fileInputs) {
    docs.push({ document_name: f.name, base64_data: await toBase64(f) });
  }

  const body = {
    query: task,
    context:   document.getElementById("ctx").value || null,
    documents: docs,
  };

  try {
    const resp = await fetch("/jobs", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    currentRunId = data.run_id;
    stopBtn.style.display = "inline-block";
    pollTimer = setInterval(poll, 1000);
  } catch(e) {
    showResult({error: true, response: e.message, documents: []});
    finishUI();
  }
}

async function poll() {
  if (!currentRunId) return;
  const resp = await fetch(`/jobs/${currentRunId}`);
  if (!resp.ok) return;
  const data = await resp.json();
  renderLog(data.events);
  setStatus(data.status);
  if (["done","error","stopped"].includes(data.status)) {
    clearInterval(pollTimer); pollTimer = null;
    document.getElementById("result").style.display = "block";
    showResult({error: data.error, response: data.response, documents: data.documents});
    finishUI();
  }
}

async function stopRun() {
  if (!currentRunId) return;
  await fetch(`/jobs/${currentRunId}/stop`, {method:"POST"});
}

function finishUI() {
  document.getElementById("btn").disabled = false;
  document.getElementById("spin").style.display = "none";
  document.getElementById("stopBtn").style.display = "none";
}

function showResult(data) {
  const errBox = document.getElementById("error-box");
  errBox.style.display = data.error ? "block" : "none";
  if (data.error) errBox.textContent = "Error: " + data.response;

  document.getElementById("response").textContent = data.response;

  const list = document.getElementById("file-list");
  list.innerHTML = "";
  for (const doc of (data.documents || [])) {
    const item = document.createElement("div");
    item.className = "file-item";
    item.innerHTML = `<span>${doc.document_name}</span>
      <a class="dl" href="${doc.download_url}" download="${doc.document_name}">Download</a>`;
    list.appendChild(item);
  }
}
</script></body></html>"""


@app.get("/health")
async def health():
    return {
        "status":         "ok",
        "model":          config.MODEL,
        "workspace_root": str(WORKSPACE_ROOT),
        "output_root":    str(OUTPUT_ROOT),
        "active_runs":    len(RUNS),
    }
