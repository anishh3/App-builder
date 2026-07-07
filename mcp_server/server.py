import sys
from pathlib import Path
import uuid

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from mcp.server.fastmcp import FastMCP

from graph.workflow import build_graph

mcp = FastMCP("AI Project Builder")


@mcp.tool()
def generate_project(prompt: str) -> str:
    """
    Generate a software project from a natural language prompt.
    """
    import uuid

    thread_id = str(uuid.uuid4())
    graph = build_graph()

    result = graph.invoke(
        {
            "user_request": prompt
        },
        config={
            "configurable": {
                "thread_id": thread_id
            }
        }
    )

    return {
        "status": "success",
        "thread_id": thread_id,
        "project_path": result["project_path"]
    }


if __name__ == "__main__":
    mcp.run()