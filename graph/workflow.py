from langgraph.graph import StateGraph, END

from graph.checkpointer import checkpointer
from graph.state import BuilderState

from agents.pm_agent import pm_agent
from agents.architect_agent import architect_agent
from agents.writer_agent import file_writer_agent
from agents.developer_agent import developer_agent
from agents.execution_agent import execution_agent
from agents.log_analyser_agent import log_analyzer_agent

from builder_tools.functions import route_after_execution


def build_graph(debug=False):

    graph = StateGraph(BuilderState)

    graph.add_node("pm", pm_agent)
    graph.add_node("architect", architect_agent)
    graph.add_node("writer", file_writer_agent)
    graph.add_node("developer", developer_agent)
    graph.add_node("execution", execution_agent)
    graph.add_node("log_analyzer", log_analyzer_agent)

    graph.set_entry_point("pm")

    graph.add_edge("pm", "architect")
    graph.add_edge("architect", "writer")
    graph.add_edge("writer", "developer")
    graph.add_edge("developer", "execution")
    graph.add_edge("execution", "log_analyzer")

    graph.add_conditional_edges(
        "log_analyzer",
        route_after_execution,  
        {
            "developer": "developer",
            END: END,
        },
    )
    if debug:
        return graph.compile(
            checkpointer=checkpointer,
            interrupt_before=["execution"],
        )

    return graph.compile(
        checkpointer=checkpointer,
    )