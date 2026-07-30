from graph.state import BuilderState


def debugger_agent(state: BuilderState):

    execution_result = state["execution_result"]

    return {
        "retry_count": state["retry_count"] + 1,
        "debug_info": {
            "root_cause": execution_result["stderr"],
            "affected_files": [],
            "instructions": "",
        },
    }