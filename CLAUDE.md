# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands
- **Run API server**: `uvicorn api.main:app --reload`
- **Install dependencies**: `pip install -r requirements.txt`

## Architecture
The project implements a multi-agent software generation pipeline using LangGraph.

### Workflow
The pipeline follows a linear sequence of agents:
`User Request` $\rightarrow$ `PM Agent` $\rightarrow$ `Architect Agent` $\rightarrow$ `Developer Agent` $\rightarrow$ `Generated Code`

### Components
- **API**: A FastAPI wrapper (`api/main.py`) providing a `/generate` endpoint to trigger the graph.
- **Graph**: Managed in `graph/workflow.py`, utilizing a shared state defined in `graph/state.py` (`BuilderState`).
- **Agents**:
    - `pm_agent`: Translates user requests into detailed requirements.
    - `architect_agent`: Designs the tech stack, folder structure, and component design.
    - `developer_agent`: Generates the full source code for the project as a JSON object.
- **Tools**:
    - `tools/llm.py`: Provides the LLM interface (defaults to Ollama `qwen2.5:1.5b`).
    - Other tools in `tools/` (e.g., `code_executor.py`, `test_runner.py`) are present in the codebase.

### State Management
The `BuilderState` tracks:
- `user_request`
- `requirements`
- `architecture`
- `generated_code`
- `test_results`
- `status`
