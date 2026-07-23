import sys
from pathlib import Path
import uuid
# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from mcp.server.fastmcp import FastMCP
from services.tasks import generate_project_task



from graph.workflow import build_graph

mcp = FastMCP("AI Project Builder")


@mcp.tool()
def generate_project(prompt: str ):

    task = generate_project_task.delay(prompt)

    return {
        "job_id": task.id,
        "status": "submitted"
    }

from celery.result import AsyncResult
from services.celery_app import celery_app


from celery.result import AsyncResult

@mcp.tool()
def get_status(job_id: str):

    task = AsyncResult(job_id, app=celery_app)

    return {
        "job_id": job_id,
        "status": task.status,
        "info": task.info,
    }




if __name__ == "__main__":
    mcp.run()