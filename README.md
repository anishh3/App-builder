# Streamlit App Builder

Turn a one-line prompt into a running Streamlit app. A multi-agent pipeline built on
**LangGraph** plans, writes, executes, and — if the generated app is broken — debugs and
retries its own output, without a human in the loop.

> **Scope:** this builds **Streamlit apps only**. Every generated project is a single-file
> Python/Streamlit script — that's a deliberate, hardcoded constraint of the execution and
> debugging pipeline (see [Scope and honest limitations](#scope-and-honest-limitations)),
> not a temporary limitation waiting to be lifted.

```
"build a personal expense tracker with category breakdown, monthly
 spending charts, and CSV export"
                    │
                    ▼
        a running Streamlit app, generated and debugged end-to-end
```

## How it works

A request flows through five specialized agents, each reading/writing a shared pipeline
state:

```
 PM Agent  ──►  Architect  ──►  Writer  ──►  Developer  ──►  Execution  ──►  Log Analyzer
(requirements)  (file/folder      (scaffolds     (writes code)  (runs the       (LLM judges
                 structure)        empty files)                  app for real)   success/failure)
                                                        ▲                              │
                                                        └────────── retry (≤3x) ───────┘
                                                              on detected failure
```

- **PM Agent** — turns the free-form user request into structured requirements.
- **Architect Agent** — decides the project's file/folder layout (no code yet).
- **Writer Agent** — scaffolds empty files matching that layout.
- **Developer Agent** — fills in real code. On a retry, it patches *only* the specific
  file(s) the debugger flagged, with the debugger's stated reason and fix instructions
  — it doesn't regenerate the whole project from scratch.
- **Execution Agent** — actually runs the generated Streamlit app in a subprocess and
  captures its output. It also drives a real headless-browser session against the app,
  because Streamlit doesn't execute a script's top-level code until a genuine client
  session connects — a detail that isn't obvious until you go looking for it, and one
  the pipeline now handles correctly.
- **Log Analyzer ("the debugger")** — an LLM reads the execution log, decides success or
  failure, and (on failure) names the exact file(s) and fix instructions to hand back to
  the Developer Agent. This decision drives the retry loop, capped at 3 attempts.

The graph is checkpointed to SQLite per run, so a build's full state history is
inspectable and resumable, not just a fire-and-forget script.

## Stack

- **Orchestration**: LangGraph (`graph/workflow.py`)
- **LLM**: Azure OpenAI (`AzureChatOpenAI`)
- **API**: FastAPI (`api/main.py`) — submits a build as a Celery task, returns a `job_id` immediately
- **Task queue**: Celery + Redis, so multiple chat sessions can build concurrently
- **UI**: Streamlit chat interface (`ui/app.py`) — persists sessions to SQLite, polls build
  progress live via a self-healing `st.fragment`
- **Generated apps**: Streamlit (Python)

## Screenshots

![Build in progress](docs/screenshots/build_in_progress.png)
*A build in progress: the pipeline streams its current stage (PM → Architect → Writer →
Developer → Execution → Log Analyzer) live into the chat.*

![Chat UI](docs/screenshots/ui_chat_empty.png)
*The chat UI: past sessions persist in the sidebar, each resumable at any time.*

![API docs](docs/screenshots/api_docs.png)
*Auto-generated FastAPI docs for the `/generate`, `/status`, and `/events` endpoints.*

## Running it locally

Requires Redis, and Azure OpenAI credentials in a `.env` file
(`AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `OPENAI_API_VERSION`,
`AZURE_OPENAI_MODEL_NAME`, `LLM_PROVIDER`).

Start these in order:

```bash
# 1. Redis (broker + result backend)
redis-server   # or: docker run -p 6379:6379 redis:7

# 2. Celery worker
celery -A services.celery_app.celery_app worker --loglevel=info --pool=threads --concurrency=4

# 3. API server
uvicorn api.main:app --reload --reload-dir api --reload-dir services --reload-dir graph --reload-dir agents --reload-dir builder_tools

# 4. Chat UI
streamlit run ui/app.py --server.port 8502
```

Then open `http://localhost:8502` and describe an app.

> **Windows note:** Celery's default pool doesn't work on Windows — `--pool=threads` is
> required for concurrent builds. The API server's `--reload-dir` flags are also load-bearing:
> without them, `--reload` watches `generated_projects/` (which the pipeline writes to while
> running) and restarts the server mid-build.

## Scope and honest limitations

- **Streamlit/Python only.** The pipeline can only build and run single-file Streamlit apps —
  `execution_agent` is hardcoded to `streamlit run app.py`, regardless of what language or
  framework a request implies.
- **No automated test suite / CI.** Verification is done via targeted manual scripts under
  `test/` (e.g. `test/test_debugger_agent.py`, which injects a real bug into a sample project
  and confirms the failure → patch → success loop end-to-end). Useful for catching real
  regressions during development, but there's no CI gate — nothing runs these automatically.
- **Self-healing has a ceiling.** The retry loop is capped at 3 attempts and depends on an
  LLM correctly diagnosing the failure from a log; it isn't guaranteed to fix every bug it
  detects.
