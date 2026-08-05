from celery import Celery
from app.core.config import get_settings

settings = get_settings()
celery_app = Celery("dmyou", broker=settings.redis_url, backend=settings.redis_url)


@celery_app.task(name="dmyou.send_instagram_dm")
def send_instagram_dm(lead_id: str, message: str) -> dict[str, str]:
    """Queue boundary for the Meta Graph API sender; credentials stay server-side."""
    return {"lead_id": lead_id, "status": "queued", "message": message}
