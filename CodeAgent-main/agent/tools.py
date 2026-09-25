# tools.py
import json, os, subprocess
from pathlib import Path
from . import history, sandbox, logger, config, runctx
from .documents import generate_document

# ── Path safety ───────────────────────────────────────────────────────────────

def safe_path(path: str) -> Path:
    """
    Resolve `path` against the CURRENT run's workspace (runctx) and confirm it
    stays inside it. Raises ValueError for any traversal attempt (../, symlinks
    that escape, etc.). Always use this before touching the filesystem.

    Every path the model gives is already relative to the workspace root, so
    a path like "code/app.py" lands at <workspace>/code/app.py. Some models
    redundantly prefix paths with the literal word "workspace/" (echoing the
    folder name from the prompt) — that used to create a nested
    workspace/workspace/... tree. Any number of leading "workspace/" segments
    are stripped defensively here so both forms resolve to the same file.
    """
    workspace = runctx.get_workspace()
    p = str(path).replace("\\", "/").lstrip("/")
    while p == "workspace" or p.startswith("workspace/"):
        p = p[len("workspace"):].lstrip("/")
    resolved = (workspace / p).resolve() if p else workspace
    if not resolved.is_relative_to(workspace):
        raise ValueError(
            f"Access denied: '{path}' resolves outside the workspace. "
            f"All file paths must stay inside {workspace}."
        )
    return resolved

# ─────────────────────────────────────────────────────────────────────────────


def bash(command: str) -> str:
    """Run a shell command and return its combined stdout and stderr."""
    try:
        result = sandbox.run(command)
    except subprocess.TimeoutExpired as e:
        return f"Timed out after {e.timeout}s. Narrow the command down."
    output = (result.stdout + result.stderr) or "(no output)"
    logger.log("tool_call", {"tool": "bash", "command": command[:200]})
    return history.cap(output)


def read_file(path: str, line_start: int = None, line_end: int = None, **_ignored) -> str:
    """Read a file and return its contents. Optionally slice by 1-based line numbers."""
    safe = safe_path(path)
    with open(safe) as f:
        if line_start is None and line_end is None:
            content = f.read()
        else:
            lines = f.readlines()
            start = max((line_start or 1) - 1, 0)
            end   = line_end if line_end is not None else len(lines)
            content = "".join(lines[start:end])
    return history.cap(content)


def write_file(path: str, content: str) -> str:
    """Create or overwrite a file."""
    safe = safe_path(path)
    safe.parent.mkdir(parents=True, exist_ok=True)
    with open(safe, "w") as f:
        f.write(content)
    return f"Wrote {safe}"


def str_replace(path: str, old_str: str, new_str: str, allow_multi_edit: bool = False) -> str:
    """Replace exact text in a file. old_str must appear exactly once."""
    safe = safe_path(path)
    with open(safe) as f:
        content = f.read()
    count = content.count(old_str)
    if count == 0:
        return f"Error: old_str not found in {path}"
    if count > 1 and not allow_multi_edit:
        return f"Error: old_str matches {count} times. Add surrounding lines to make it unique."
    with open(safe, "w") as f:
        f.write(content.replace(old_str, new_str))
    return f"Replaced {count} match(es) in {path}"


def gen_doc(content_json: dict, doc_type: str, filename: str) -> str:
    """
    Generate a document from structured content.
    doc_type: pdf | docx | xlsx | html
    content_json: { title, sections: [{heading, type, content, columns?}] }
    Returns the output file path.
    """
    # Build and validate the complete final output path before passing it anywhere.
    # safe_path() resolves all ../ and symlinks — nothing escapes the workspace.
    validated = safe_path(os.path.join("output", f"{filename}.{doc_type}"))
    validated.parent.mkdir(parents=True, exist_ok=True)
    return generate_document(content_json, doc_type, str(validated))


def execute(tool_call):
    """Dispatch one tool call. All errors come back as strings — never raises."""
    name = tool_call["function"]["name"]
    try:
        args = json.loads(tool_call["function"]["arguments"])
    except json.JSONDecodeError as e:
        return {}, f"Error: arguments were not valid JSON ({e})."
    if name not in TOOLS:
        return args, f"Error: no tool named '{name}'. Available: {', '.join(TOOLS)}."
    try:
        logger.log("tool_call", {"tool": name})
        result = TOOLS[name](**args)
        logger.log("tool_result", {"tool": name, "ok": True})
        return args, result
    except Exception as e:
        logger.error("tool_error", {"tool": name, "error": str(e)})
        return args, f"Error: {name} failed — {type(e).__name__}: {e}"


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Run a shell command and return stdout + stderr combined.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to run"}
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": (
                "Read a file and return its contents. Optionally pass line_start / "
                "line_end (1-based, inclusive) to read only part of a large file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path":       {"type": "string", "description": "Path to read"},
                    "line_start": {"type": "integer", "description": "Optional first line (1-based)"},
                    "line_end":   {"type": "integer", "description": "Optional last line (1-based, inclusive)"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create a file or overwrite it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path":    {"type": "string", "description": "File path"},
                    "content": {"type": "string", "description": "Full file content"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "str_replace",
            "description": (
                "Replace exact text in a file. old_str must appear exactly once — "
                "add surrounding lines if needed to make it unique."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path":             {"type": "string"},
                    "old_str":          {"type": "string", "description": "Exact text to find"},
                    "new_str":          {"type": "string", "description": "Replacement text"},
                    "allow_multi_edit": {"type": "boolean", "description": "Replace all matches"},
                },
                "required": ["path", "old_str", "new_str"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gen_doc",
            "description": (
                "Generate a document from structured content. "
                "Use for reports, summaries, data tables, and code documentation. "
                "doc_type: pdf | docx | xlsx | html"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "content_json": {
                        "type": "object",
                        "description": (
                            "Document content. Shape: "
                            '{"title": "...", "metadata": {"author": "...", "date": "auto"}, '
                            '"sections": [{"heading": "...", "type": "text|code|table", "content": ..., "columns": ["col1"]}]}. '
                            'For type "text" or "code", content is a plain string. '
                            'For type "table", content MUST be a real JSON array of arrays — one array per row, '
                            'each cell a string or number — for example: '
                            '"content": [[1000, 0.5, 60], [2000, 1.0, 45]], "columns": ["Count", "Speed", "FPS"]. '
                            "Never send table content as a string of any kind (not CSV text, not a stringified "
                            "list like \"[[1000, 0.5, 60]]\") — it must be the actual nested array."
                        ),
                    },
                    "doc_type": {
                        "type": "string",
                        "enum": ["pdf", "docx", "xlsx", "html"],
                    },
                    "filename": {
                        "type": "string",
                        "description": "Output filename without extension",
                    },
                },
                "required": ["content_json", "doc_type", "filename"],
            },
        },
    },
]

TOOLS = {
    "bash":       bash,
    "read_file":  read_file,
    "write_file": write_file,
    "str_replace": str_replace,
    "gen_doc":    gen_doc,
}
