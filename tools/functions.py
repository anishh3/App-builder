
from langgraph.graph import StateGraph, END
def route_after_execution(state):

    if state["execution_status"] == "failed":
        return "debugger"
    else:
      print("EXECUTION STATUS:", state["execution_status"])
    return END