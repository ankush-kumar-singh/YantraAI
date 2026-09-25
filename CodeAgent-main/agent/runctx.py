# runctx.py
# Holds the CURRENT run's workspace folder in a contextvar rather than a
# module-level global. asyncio.to_thread() copies the calling context into
# the worker thread, so each run gets its own isolated value here even when
# several runs execute concurrently — one run's files can never bleed into
# another's. Set once via set_workspace() at the start of a run; read by
# tools.safe_path() and sandbox.run() for that run's whole lifetime.
import contextvars
from pathlib import Path
from . import config

_workspace = contextvars.ContextVar("workspace", default=Path(config.WORKSPACE_ROOT).resolve())


def set_workspace(path) -> Path:
    p = Path(path).resolve()
    _workspace.set(p)
    return p


def get_workspace() -> Path:
    return _workspace.get()
