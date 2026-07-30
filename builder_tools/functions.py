from langgraph.graph import END

from graph.state import BuilderState

MAX_RETRIES = 3


def route_after_execution(state: BuilderState):

    execution_result = state["execution_result"]

    if execution_result["status"] == "success":
        return END

    if state["retry_count"] >= MAX_RETRIES:
        return END

    return "debugger"