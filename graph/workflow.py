from langgraph.graph import StateGraph
from langgraph.graph import END

from graph.state import BuilderState

from agents.pm_agent import pm_agent
from agents.architect_agent import architect_agent
from agents.developer_agent import developer_agent
from agents.writer_agent import file_writer_agent


def build_graph():

    graph = StateGraph(BuilderState)

    graph.add_node("pm", pm_agent)
    graph.add_node("architect", architect_agent)
    graph.add_node("developer", developer_agent)
    graph.add_node("writer", file_writer_agent)

    graph.set_entry_point("pm")

    graph.add_edge("pm", "architect")
    graph.add_edge("architect", "writer")
    # graph.add_edge("writer", END)
    graph.add_edge("writer", "developer")
    graph.add_edge("developer", END)

    # graph.add_edge("writer", END)

    return graph.compile()
