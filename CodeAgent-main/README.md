# Coding Agent

A stateless Python coding agent exposed as a FastAPI endpoint. One JSON request in, one JSON response out. The agent works fully autonomously and returns every file it produced as base64.

## How to Get It Running

### Requirements

* Python **3.9 or newer**
* An OpenAI-compatible LLM endpoint: Groq, llama.cpp server, or similar
* Optional on Linux: `bubblewrap`

### Install

Run from the `coding-agent/` folder:

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Configure

```bash
cp .env.example .env
```

Edit `.env`.

For Groq:

```env
BASE_URL=https://api.groq.com/openai/v1
API_KEY=your_groq_key_here
MODEL=llama3-8b-8192
CONTEXT_WINDOW=32000
```

For llama.cpp:

```bash
./llama-server -m model.gguf --port 8080
```

Then:

```env
BASE_URL=http://localhost:8080/v1
API_KEY=none
MODEL=local
CONTEXT_WINDOW=4096
```

### Start the Server

```bash
uvicorn agent.main:app --host 0.0.0.0 --port 8000
```

Check the server:

```bash
curl http://localhost:8000/health
```

## Endpoints

### `POST /run`

Runs the task and waits until it finishes.

```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"task": "Write a Python binary search with tests", "context": "Use pytest"}'
```

### `POST /jobs`

Starts the task in the background and returns a `run_id`.

### `GET /jobs/{run_id}`

Returns the current status, event log, response, and documents when finished.

### `POST /jobs/{run_id}/stop`

Requests cancellation of a running task.

## JSON Format

### Request

```json
{
  "task": "Write a Python binary search with tests",
  "context": "Use pytest",
  "documents": [
    {
      "document_name": "example.txt",
      "base64_data": "..."
    }
  ]
}
```

* `task` — required
* `context` — optional
* `documents` — optional

### Response

```json
{
  "error": false,
  "response": "Plain-English summary, or the error description",
  "documents": [
    {
      "document_name": "binary_search.py",
      "base64_data": "..."
    }
  ]
}
```

## Folder Structure

```text
coding-agent/
│
├── agent/
│   ├── main.py
│   ├── config.py
│   ├── runctx.py
│   ├── llm.py
│   ├── tools.py
│   ├── sandbox.py
│   ├── history.py
│   ├── compact.py
│   ├── documents.py
│   └── logger.py
│
├── requirements.txt
├── .env.example
└── SETUP_GUIDE.md
```

* `main.py` — FastAPI app and entry point
* `config.py` — environment variables
* `runctx.py` — per-run workspace context
* `llm.py` — LLM client and system prompt
* `tools.py` — tool functions and schemas
* `sandbox.py` — subprocess sandbox
* `history.py` — tool output handling
* `compact.py` — context compaction
* `documents.py` — PDF / DOCX / XLSX / HTML generation
* `logger.py` — JSON event and error log

Runtime folders:

```text
workspace_runs/<run_id>/input/
workspace_runs/<run_id>/code/
workspace_runs/<run_id>/output/

outputs/<run_id>/
logs/agent.json
```

Each run gets its own folder named by run ID.

## Troubleshooting

| Problem                                       | Fix                                                                          |
| --------------------------------------------- | ---------------------------------------------------------------------------- |
| `KeyError: 'BASE_URL'`                        | Create `.env` and fill in the required values.                               |
| `ModuleNotFoundError` / relative import error | Start uvicorn from the `coding-agent/` folder using `agent.main:app`.        |
| `Connection error`                            | Check `BASE_URL` or make sure the llama.cpp server is running.               |
| Rate-limit errors                             | The client retries up to 5 times. Set `LLM_MIN_INTERVAL` to space calls out. |
| `Reached max iterations`                      | Increase `MAX_ITERATIONS`.                                                   |
| Commands time out                             | Increase `SANDBOX_TIMEOUT`.                                                  |
| Small context fills quickly                   | Compaction runs automatically at 85% of `CONTEXT_WINDOW`.                    |
