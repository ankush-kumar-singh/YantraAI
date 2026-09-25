# compact.py
# One LLM call with no tools: read the transcript, write a handoff note.
# The note replaces the compacted messages so context stays within budget.
from . import config, history, logger

COMPACT_PROMPT = """You are compacting the working memory of an autonomous coding agent.
Read the transcript and write a handoff note so the agent can continue without it.

Include:
- the task and any constraints from the user
- what has been done so far
- every file written, with its path
- commands that were run and their key results
- errors that are still unresolved
- what remains to be done

Be concise and factual. Output the note only."""


def needed(usage):
    """True when the last prompt crossed COMPACT_AT of the context window."""
    return usage["prompt_tokens"] > config.CONTEXT_WINDOW * config.COMPACT_AT


def _render(messages):
    """Flatten messages into plain text for the summariser."""
    lines = []
    for m in messages:
        role = m.get("role", "")
        if role == "tool":
            lines.append(f"[tool result] {str(m.get('content') or '')[:1500]}")
            continue
        text = str(m.get("content") or "")
        if text:
            lines.append(f"[{role}] {text[:2000]}")
        for tc in m.get("tool_calls") or []:
            fn = tc.get("function", {})
            lines.append(f"[{role} called {fn.get('name')}] {str(fn.get('arguments', ''))[:1500]}")
    return "\n".join(lines)


def compact(messages):
    """Summarise older messages into a handoff note. Returns the trimmed message list."""
    from . import llm   # imported here to avoid a circular import

    head, body = messages[:2], messages[2:]     # system prompt + original task
    if len(body) < 2:
        return messages

    # Keep the newest messages that fit inside COMPACT_TO of the window.
    budget    = int(config.CONTEXT_WINDOW * config.COMPACT_TO)
    keep_from = len(body) - 1                   # the newest message is always kept
    used      = history.estimate(head) + history.estimate(body[keep_from:])
    for i in range(len(body) - 2, -1, -1):
        cost = history.estimate([body[i]])
        if used + cost > budget:
            break
        used     += cost
        keep_from = i

    # Never start the kept tail on a tool result — its assistant call would be gone.
    while keep_from < len(body) - 1 and body[keep_from].get("role") == "tool":
        keep_from += 1

    old, recent = body[:keep_from], body[keep_from:]
    if not old:
        return messages

    transcript = _render(old)[-config.CONTEXT_WINDOW * 2:]
    try:
        resp = llm.client.chat.completions.create(
            model=config.MODEL,
            messages=[
                {"role": "system", "content": COMPACT_PROMPT},
                {"role": "user",   "content": transcript},
            ],
        )
        note = (resp.choices[0].message.content or "").strip()
    except Exception as e:
        logger.error("compact_error", {"error": str(e)})
        note = ""

    if not note:
        note = "Earlier steps were trimmed to save context. Check the files in the workspace for current state."

    logger.log("compact", {"messages_before": len(messages), "messages_dropped": len(old)})

    task = {
        "role":    "user",
        "content": str(head[1].get("content") or "")
                   + "\n\nHANDOFF NOTE (earlier work, compacted):\n" + note,
    }
    return [head[0], task] + recent
