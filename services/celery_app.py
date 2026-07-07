from celery import Celery

celery_app = Celery(
    "ai_builder",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
    include=["services.tasks"],
)

celery_app.conf.update(
    task_track_started=True,
)