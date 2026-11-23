import time
import logging
from celery import Celery
from app.core.config import get_settings
from app.services.instagram_client import InstagramGraphClient

logger = logging.getLogger("dmyou.worker")
settings = get_settings()
celery_app = Celery("dmyou", broker=settings.redis_url, backend=settings.redis_url)
ig_client = InstagramGraphClient()


@celery_app.task(name="dmyou.send_instagram_dm")
def send_instagram_dm(
    recipient_id: str,
    message: str,
    comment_id: str | None = None,
    button_url: str | None = None,
    button_title: str | None = None,
    delay_seconds: int = 2,
) -> dict:
    """
    Queue boundary for Instagram Direct Messages with natural rate-limit jitter
    to safeguard creator accounts against automated spam penalties.
    """
    if delay_seconds > 0:
        time.sleep(delay_seconds)

    logger.info("Executing DM delivery to recipient: %s", recipient_id)
    return ig_client.send_direct_message(
        recipient_id=recipient_id,
        message=message,
        comment_id=comment_id,
        button_url=button_url,
        button_title=button_title,
    )


@celery_app.task(name="dmyou.send_comment_reply")
def send_comment_reply(comment_id: str, reply_text: str, delay_seconds: int = 1) -> dict:
    """Post public comment replies to increase algorithmic reach and notify the lead."""
    if delay_seconds > 0:
        time.sleep(delay_seconds)

    logger.info("Executing public comment reply for comment %s", comment_id)
    return ig_client.reply_to_comment(comment_id=comment_id, reply_text=reply_text)
