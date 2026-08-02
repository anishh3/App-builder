from langgraph.graph import END

MAX_RETRIES = 3


def route_after_execution(state):

    if state["log_analysis"]["status"] == "success":
        return END

    if state["retry_count"] >= MAX_RETRIES:

        print("\n" + "=" * 80)
        print("MAXIMUM DEBUG RETRIES REACHED")
        print("=" * 80)

        return END

    return "developer"