# llm.py
import re, threading, time
from openai import OpenAI
from . import config, logger
from .tools import TOOL_SCHEMAS

client = OpenAI(base_url=config.BASE_URL, api_key=config.API_KEY)

SYSTEM_PROMPT = """
You are a coding and document agent. You work autonomously — no human will respond.
Complete the task fully before stopping.

You can write code in Python, JavaScript, Java, Node.js, HTML, and CSS.
You can run code to check it works and fix any errors.
You can generate documents (PDF, DOCX, XLSX, HTML) from structured content.

Every path you use is ALREADY relative to your workspace root — never prefix a
path with "workspace/". Use these paths exactly:
- code/<file>    — all code you write
- output/<file>  — documents land here automatically via gen_doc (give it a filename only)
- input/<file>   — files the user uploaded, if any

Tools available:
- bash         — run any shell command; check errors and fix them
- read_file    — read a file (optionally a line range, for large files)
- write_file   — create or overwrite a file
- str_replace  — edit a specific part of a file (old_str must be unique)
- gen_doc      — generate a PDF / DOCX / XLSX / HTML document

Rules:
1. Figure out the task type from the query — code, document, calculation, or both.
2. For code tasks: write the code, run it with bash, fix errors, repeat until it works.
3. For document tasks: structure the content into sections, call gen_doc.
4. For calculation tasks: write a short Python script, run it, report the result.
5. For both: write the code first, then document it.
6. Never ask the user anything — decide and proceed.
7. When finished, stop and do not call any more tools.
"""

_WAIT_RE = re.compile(r"try again in ([\d.]+)\s*s", re.IGNORECASE)

_throttle_lock = threading.Lock()
_last_call_at  = 0.0


def _throttle():
    """Optional minimum gap between LLM calls (config.LLM_MIN_INTERVAL), shared
    across all concurrent runs — helps stay under a low per-minute token/request
    limit on a free tier instead of only reacting to 429s after they happen."""
    if config.LLM_MIN_INTERVAL <= 0:
        return
    global _last_call_at
    with _throttle_lock:
        wait = _last_call_at + config.LLM_MIN_INTERVAL - time.time()
        if wait > 0:
            time.sleep(wait)
        _last_call_at = time.time()


def call_llm(messages, retries=5, wait=5):
    """Call the LLM. Handles rate limits, transient tool-schema errors, and
    timeouts. Returns (message_dict, usage_dict)."""
    for attempt in range(retries):
        _throttle()
        try:
            logger.log("llm_call", {"attempt": attempt+1, "model": config.MODEL})
            resp = client.chat.completions.create(
                model=config.MODEL,
                messages=messages,
                tools=TOOL_SCHEMAS,
            )
            msg   = resp.choices[0].message
            usage = {
                "prompt_tokens":     resp.usage.prompt_tokens,
                "completion_tokens": resp.usage.completion_tokens,
            }
            logger.log("llm_ok", {"prompt": usage["prompt_tokens"],
                                   "completion": usage["completion_tokens"]})
            return msg.model_dump(exclude_none=True), usage

        except Exception as e:
            err = str(e).lower()
            logger.error("llm_error", {"attempt": attempt+1, "error": str(e)})

            is_rate_limit = "rate_limit" in err or "rate limit" in err or "429" in err
            is_bad_tool   = "tool call validation failed" in err or "not in request.tools" in err

            if is_rate_limit:
                m = _WAIT_RE.search(err)
                delay = float(m.group(1)) + 0.5 if m else wait * (attempt + 1)
                delay = min(delay, 60)
                logger.error("rate_limit", {"wait_seconds": delay})
                if attempt == retries - 1:
                    raise TimeoutError(
                        f"Rate limited after {retries} attempts — wait a bit and try again."
                    )
                time.sleep(delay)
            elif "timeout" in err:
                logger.error("llm_timeout", {"attempt": attempt+1})
                if attempt == retries - 1:
                    raise TimeoutError(f"LLM timed out after {retries} attempts")
            elif is_bad_tool:
                # The model tried to call a tool that doesn't exist (a hosted
                # "built-in" tool name it hallucinated, not one we registered).
                # The whole request gets rejected before any of our tools run —
                # this is not our bug, just retry the same turn.
                logger.error("bad_tool_call", {"attempt": attempt+1})
                if attempt == retries - 1:
                    raise
            else:
                raise
    raise Exception(f"LLM failed after {retries} attempts")
