# config.py
import os
from pathlib import Path

ENV_FILE = Path.home() / ".agents" / "env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip())

# LLM — set BASE_URL + API_KEY for any OpenAI-compatible server
# For Groq:      BASE_URL=https://api.groq.com/openai/v1
# For llama.cpp: BASE_URL=http://localhost:8080/v1  API_KEY=none
BASE_URL       = os.environ["BASE_URL"]
API_KEY        = os.environ["API_KEY"]
MODEL          = os.environ.get("MODEL", "llama3-8b-8192")

CONTEXT_WINDOW = int(os.environ.get("CONTEXT_WINDOW", 32_000))
COMPACT_AT     = 0.85   # compact when prompt crosses this fraction
COMPACT_TO     = 0.35   # cut back to this fraction after compaction

MAX_ITERATIONS = int(os.environ.get("MAX_ITERATIONS", 20))
SANDBOX_TIMEOUT= int(os.environ.get("SANDBOX_TIMEOUT", 30))

# Minimum seconds between LLM calls, across all runs. Set this on a rate-limited
# free tier (e.g. 3-5s on Groq's free plan) to space requests out proactively
# instead of only reacting to 429s after they happen. 0 = no throttle.
LLM_MIN_INTERVAL = float(os.environ.get("LLM_MIN_INTERVAL", 0))

LOG_FILE       = os.environ.get("LOG_FILE", "./logs/agent.json")
LOG_LEVEL      = os.environ.get("LOG_LEVEL", "all")   # all | errors

# WORKSPACE_ROOT holds one subfolder per run (named by run_id), never wiped —
# this is what gives every chat/run its own history instead of one shared,
# repeatedly-wiped "workspace" folder.
WORKSPACE_ROOT = os.environ.get("WORKSPACE_ROOT", os.environ.get("WORKSPACE", "./workspace_runs"))
# OUTPUT_ROOT is where finished output files are copied once a run completes —
# outside any per-run scratch folder, so results are never lost or nested.
OUTPUT_ROOT    = os.environ.get("OUTPUT_ROOT", "./outputs")

# Kept for backward compatibility with any code that still reads config.WORKSPACE.
WORKSPACE      = WORKSPACE_ROOT
