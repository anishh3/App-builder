from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from graph.state import BuilderState

from agents.pm_agent import pm_agent
from agents.architect_agent import architect_agent
from agents.writer_agent import file_writer_agent
from agents.developer_agent import developer_agent
from agents.execution_agent import execution_agent
from agents.debugger_agent import debugger_agent

from builder_tools.functions import route_after_execution

memory = MemorySaver()


def build_graph():

    graph = StateGraph(BuilderState)

    graph.add_node("pm", pm_agent)
    graph.add_node("architect", architect_agent)
    graph.add_node("writer", file_writer_agent)
    graph.add_node("developer", developer_agent)
    graph.add_node("execution", execution_agent)
    graph.add_node("debugger", debugger_agent)

    graph.set_entry_point("pm")

    graph.add_edge("pm", "architect")
    graph.add_edge("architect", "writer")
    graph.add_edge("writer", "developer")
    graph.add_edge("developer", "execution")

    graph.add_conditional_edges(
        "execution",
        route_after_execution,
        {
            "debugger": "debugger",
            END: END,
        },
    )

    # Retry loop
    graph.add_edge("debugger", "developer")

    return graph.compile(checkpointer=memory)