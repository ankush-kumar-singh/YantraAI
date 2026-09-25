# history.py
# Keeps the context small without touching the prefix (system + task messages).
#   cap    — trim a fresh tool result, spill the full text to a temp file
#   strip  — shrink tool results the model has already seen
#   fit    — drop old tool output entirely (last resort)
#   sweep  — delete spill files from earlier turns
import os
import tempfile
from . import config

CAP  = 10_000   # chars shown inline from a fresh tool result
STUB = 300      # chars kept after the turn ends
HARD = 0.95     # fit() keeps the prompt under this fraction of the window

DROPPED = "[old tool output dropped to save context]"

_SPILL_DIR = os.path.join(tempfile.gettempdir(), "agent_spill")
_spilled   = []   # list of (path, turn_created)
_turn      = 0


def estimate(messages):
    """Rough token count for a message list (about 4 characters per token)."""
    chars = 0
    for m in messages:
        chars += len(str(m.get("content") or ""))
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", {})
            chars += len(fn.get("name", "")) + len(fn.get("arguments", ""))
    return chars // 4


def cap(text):
    """Return text unchanged if short. Otherwise show the first CAP chars and spill the rest."""
    if len(text) <= CAP:
        return text
    os.makedirs(_SPILL_DIR, exist_ok=True)
    fd, path = tempfile.mkstemp(prefix="out_", suffix=".txt", dir=_SPILL_DIR)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    _spilled.append((path, _turn))
    return (
        text[:CAP]
        + f"\n... [output trimmed: showing {CAP} of {len(text)} chars. "
          f"Full output saved to {path} — page through it with head, tail or grep.]"
    )


def strip(messages):
    """Shrink every tool result the model has already responded to down to STUB chars."""
    last_assistant = -1
    for i, m in enumerate(messages):
        if m.get("role") == "assistant":
            last_assistant = i
    if last_assistant < 0:
        return
    for m in messages[:last_assistant]:
        if m.get("role") != "tool":
            continue
        content = m.get("content") or ""
        if len(content) > STUB:
            m["content"] = content[:STUB] + f"\n... [trimmed {len(content) - STUB} chars]"


def fit(messages):
    """Last resort: drop the oldest tool output until the prompt fits the window."""
    budget = int(config.CONTEXT_WINDOW * HARD)
    total  = estimate(messages)
    for m in messages:
        if total <= budget:
            return
        if m.get("role") == "tool" and m.get("content") != DROPPED:
            before       = len(str(m.get("content") or "")) // 4
            m["content"] = DROPPED
            total       -= before - len(DROPPED) // 4


def sweep():
    """Delete spill files from earlier turns. Files from the current turn survive one more turn."""
    global _turn
    _turn += 1
    keep = []
    for path, turn in _spilled:
        if turn < _turn - 1:
            try:
                os.remove(path)
            except OSError:
                pass
        else:
            keep.append((path, turn))
    _spilled[:] = keep
