# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Environment gotcha (read this first)

This machine has **multiple conda environments** with their own copies of `python`/`pip`/`uv`/`mcp` (at least `agent-builder` and `myenv`, plus a standalone system Python). The project's real environment is **`agent-builder`**. A bare `python`, `pip`, or `uv` invoked from a generic shell can silently resolve to the wrong environment and give misleading results (e.g. "package not installed" when it's actually installed under `agent-builder`). Always verify against the explicit interpreter when it matters:

```
C:\Users\anish\anaconda3\envs\agent-builder\python.exe
```

`requirements.txt` is currently empty (0 bytes) — it does not reflect real dependencies. Don't trust `pip install -r requirements.txt` to set up the environment; check what's actually installed in `agent-builder` directly instead.

## Development Commands

Run the three services separately, in this order (Redis first):

- **Redis** (broker + result backend, expected at `redis://localhost:6379/0`): must be running before anything else works.
- **Celery worker**: `celery -A services.celery_app.celery_app worker --loglevel=info --pool=threads --concurrency=4`
  (Windows can't use Celery's default prefork pool, and `--pool=solo` — used earlier in this project — processes exactly one task at a time, so different chat sessions' builds can't run concurrently. `--pool=threads` (stdlib `concurrent.futures.ThreadPoolExecutor`, no extra dependency) gives real parallelism for the mostly I/O-bound agent work. This is safe with the shared `checkpoints.db` connection specifically because `langgraph.checkpoint.sqlite.SqliteSaver` wraps its own connection access in an internal `threading.Lock()` — verified directly in the installed library source, not assumed. Don't reintroduce `--pool=solo` without re-checking this reasoning still holds.)
- **API server**: `uvicorn api.main:app --reload --reload-dir api --reload-dir services --reload-dir graph --reload-dir agents --reload-dir builder_tools`
  (**Do not** run plain `uvicorn api.main:app --reload` — by default `--reload` watches the entire project directory, including `generated_projects/`. The pipeline itself writes `.py` files there while running, which triggers uvicorn to kill and restart the server mid-request — this will sever any open `/events/{job_id}` SSE connection with a raw `httpx.RemoteProtocolError`. Scoping `--reload-dir` to the actual source folders avoids this.)
- **Builder UI**: `streamlit run ui/app.py --server.port 8502` (port 8502 avoids the 8501-8600 range every *generated* app picks a free port from)

There is no automated test suite and no frontend build step. `agents/test_graph.py` is a manual invocation script, not a real test.

## Architecture

This is an async, multi-agent app-generation pipeline: an HTTP request kicks off a LangGraph pipeline that uses an LLM to turn a one-line prompt into a runnable Streamlit app.

**Request flow**: `api/main.py` (FastAPI) → enqueues a Celery task (`services/tasks.py: generate_project_task`) → `services/project_service.py: generate_project()` → compiles and runs the LangGraph pipeline in `graph/workflow.py`.

- `POST /generate` submits a prompt and returns a `job_id` immediately (`task.delay(...)`); it does not run the pipeline inline.
- `GET /status/{job_id}` does a single `AsyncResult` poll against the Celery/Redis backend.
- `GET /events/{job_id}` streams live progress via SSE (`sse_starlette.EventSourceResponse`), polling `AsyncResult` server-side and normalizing Celery's three different `info` shapes (PROGRESS-meta dict, SUCCESS-full-`BuilderState` dict, FAILURE-exception) into one flat JSON envelope. **Currently unused** — `ui/app.py` used to consume it via a blocking `httpx_sse` call, but that was replaced (see below) because a blocking call gets torn down by Streamlit's rerun model the moment the user does anything else (e.g. switches chat sessions). Left in place in case a future non-Streamlit client wants it.

**`ui/app.py`** is a Streamlit chat UI (`streamlit run ui/app.py --server.port 8502`), not a single-shot form — a sidebar lists persisted chat sessions (backed by `ui/chat_store.py`, a separate SQLite file `chat_sessions.db`, intentionally distinct from the pipeline's own `checkpoints.db`), and the main pane replays each session's messages via `st.chat_message`. Live build progress renders inline per-message via a `st.fragment(run_every=2)`-decorated function that polls `GET /status/{job_id}` directly — chosen over SSE specifically because a `st.fragment` reruns independently on its own timer and self-heals (re-fetches current state) whenever the user navigates away and back, unlike a blocking stream. Only non-terminal (`status == "PROGRESS"`) messages mount a fragment; once a build reaches `SUCCESS`/`FAILURE` the result is persisted to SQLite and rendered statically with no further polling.

**The LangGraph pipeline** (`graph/workflow.py`, state schema in `graph/state.py: BuilderState`) is a linear `StateGraph` with one feedback loop:

```
pm → architect → writer → developer → execution → log_analyzer ─┬─→ END (success or MAX_RETRIES=3 hit)
                              ↑___________________________________┘ (failure, retry_count < 3)
```

The retry decision lives in `builder_tools/functions.py: route_after_execution`, not in the graph definition itself. The graph is checkpointed to SQLite (`graph/checkpointer.py` → `checkpoints.db`, `SqliteSaver`) keyed by a per-run `thread_id`; `build_graph(debug=True)` additionally sets `interrupt_before=["execution"]` for step-through debugging.

**Agents** (`agents/`) are plain functions that read/write slices of `BuilderState` — no agent framework, no tool-calling, just LLM prompt → parsed JSON or file writes:

- `pm_agent` — user request → requirements JSON (stored as a raw string in state, not a parsed dict, despite `BuilderState` typing `requirements` as `dict`)
- `architect_agent` — requirements → structure-only plan (`project_name`, `folders`, `files`); explicitly instructed not to write any code
- `writer_agent` (`file_writer_agent`) — creates `generated_projects/<project_name>/` and touches empty placeholder files from the architecture's file list
- `developer_agent` — fills in file contents. Behaves differently on first pass (generate every file from scratch) vs. a debug pass (patch only the specific files `log_analysis["files"]` names)
- `execution_agent` — **hardcoded to Streamlit**: always runs `streamlit run app.py --server.port <port>` in the generated project directory and captures output to `streamlit.log`. `<port>` is picked dynamically per run (`_find_free_port()`, scans 8501-8600) rather than always 8501, specifically so concurrent builds from different chat sessions don't collide — every generated project is still assumed to be a Streamlit app; there's no generic executor despite what older docs implied.
- `log_analyzer_agent` (in `agents/log_analyser_agent.py`) — this is the pipeline's debugger. It reads `streamlit.log`, has the LLM decide success/failure + which files need fixing, and that decision drives `route_after_execution`. An earlier standalone `debugger_agent.py` was removed in favor of this.

All LLM calls go through `builder_tools/llm.py: get_llm()`, which is hardcoded to **Azure OpenAI** (`AzureChatOpenAI`) — not Ollama, despite what older documentation may say. Each agent calls `get_llm()` fresh rather than sharing a client. Required `.env` keys: `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `OPENAI_API_VERSION`, `AZURE_OPENAI_MODEL_NAME`, `LLM_PROVIDER`.

**`builder-client/`** is not a working frontend — it's effectively empty aside from a stray, accidentally-committed `node_modules/electron` binary from an unrelated commit. Treat it as nonexistent rather than as a scaffold to extend.
