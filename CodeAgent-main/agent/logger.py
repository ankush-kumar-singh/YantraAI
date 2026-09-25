# logger.py
import json
import os
from datetime import datetime, timezone
from . import config

def _write(entry):
    os.makedirs(os.path.dirname(config.LOG_FILE), exist_ok=True)
    with open(config.LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def log(event, data={}):
    """Info event. Skipped when LOG_LEVEL=errors."""
    if config.LOG_LEVEL == "errors":
        return
    _write({"ts": datetime.now(timezone.utc).isoformat(),
            "level": "INFO", "event": event, "data": data})

def error(event, data={}):
    """Error event. Always written."""
    _write({"ts": datetime.now(timezone.utc).isoformat(),
            "level": "ERROR", "event": event, "data": data})
