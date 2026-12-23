from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "flowforge",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.workflow_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
celery_app.conf.beat_schedule = {
    "dispatch-scheduled-workflows-every-minute": {
        "task": "dispatch_scheduled_workflows",
        "schedule": 60.0,
    }
}