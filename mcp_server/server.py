import sys
from pathlib import Path
import uuid
from services.tasks import generate_project_task

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from mcp.server.fastmcp import FastMCP

from graph.workflow import build_graph

mcp = FastMCP("AI Project Builder")


@mcp.tool()
def generate_project(prompt: str):

    task = generate_project_task.delay(prompt)

    return {
        "job_id": task.id,
        "status": "submitted"
    }


if __name__ == "__main__":
    mcp.run()