from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "calibration_system_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task(name="tasks.check_calibration_due_dates")
def check_calibration_due_dates() -> dict:
    return {"status": "completed", "checked_window_days": 14}
