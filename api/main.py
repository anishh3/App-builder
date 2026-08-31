import asyncio
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI
from pydantic import BaseModel
from celery.result import AsyncResult
from sse_starlette.sse import EventSourceResponse

from services.tasks import generate_project_task
from services.celery_app import celery_app

app = FastAPI(title="AI Project Builder")


class GenerateRequest(BaseModel):
    prompt: str


@app.post("/generate")
def generate_project(request: GenerateRequest):
    task = generate_project_task.delay(request.prompt)
    return {
        "job_id": task.id,
        "status": "submitted",
    }


@app.get("/status/{job_id}")
def get_status(job_id: str):
    task = AsyncResult(job_id, app=celery_app)
    return {
        "job_id": job_id,
        "status": task.status,
        "info": task.info,
    }


@app.get("/events/{job_id}")
async def event_stream(job_id: str):
    async def generator():
        last_sig = None
        while True:
            result = AsyncResult(job_id, app=celery_app)
            status, info = result.status, result.info
            payload = {"status": status}

            if status == "PROGRESS" and isinstance(info, dict):
                payload.update(
                    phase=info.get("phase"),
                    current_agent=info.get("current_agent"),
                    retry=info.get("retry"),
                    max_retries=info.get("max_retries"),
                )
                sig = (status, payload["current_agent"], payload["retry"])
            elif status == "SUCCESS":
                payload["execution_output"] = (
                    info.get("execution_output") if isinstance(info, dict) else None
                )
                sig = (status,)
            elif status == "FAILURE":
                payload["error"] = str(info)
                sig = (status,)
            else:
                sig = (status,)

            if sig != last_sig:
                last_sig = sig
                yield {"event": "status", "data": json.dumps(payload)}

            if status in ("SUCCESS", "FAILURE", "REVOKED"):
                return

            await asyncio.sleep(1)

    return EventSourceResponse(generator())
