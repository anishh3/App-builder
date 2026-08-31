from services.celery_app import celery_app
from services.project_service import generate_project


@celery_app.task(bind=True)
def repro_task(self):
    self.update_state(state="SUCCESS", meta={"phase": "completed", "tiny": True})
    return {"big": "value", "execution_output": "http://localhost:9999"}


@celery_app.task(bind=True)
def generate_project_task(self, prompt: str):

    print(f"Task {self.request.id} started")

    result = generate_project(prompt, task=self)

    print(f"Task {self.request.id} completed")

    return result