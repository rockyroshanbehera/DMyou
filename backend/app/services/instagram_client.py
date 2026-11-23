import hashlib
import hmac
import logging
from typing import Any
import httpx
from app.core.config import get_settings

logger = logging.getLogger("dmyou.instagram_client")
settings = get_settings()


class InstagramGraphClient:
    """Client for Meta's Instagram Graph API with seamless mock simulation fallback."""

    def __init__(self) -> None:
        self.api_version = settings.meta_api_version
        self.access_token = settings.meta_page_access_token
        self.account_id = settings.instagram_account_id
        self.app_secret = settings.meta_app_secret
        self.base_url = f"https://graph.facebook.com/{self.api_version}"

    @property
    def is_live(self) -> bool:
        """Returns True if live Meta API credentials are configured."""
        return bool(self.access_token and self.account_id)

    def verify_signature(self, payload: bytes, signature_header: str | None) -> bool:
        """Validate Meta's X-Hub-Signature-256 header using SHA256 HMAC."""
        if not self.app_secret:
            # If no secret configured, allow requests in local/dev mode
            return True
        if not signature_header or not signature_header.startswith("sha256="):
            return False

        expected_sig = signature_header.split("sha256=", 1)[1].strip()
        computed = hmac.new(self.app_secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(computed, expected_sig)

    def send_direct_message(
        self,
        recipient_id: str,
        message: str,
        comment_id: str | None = None,
        button_url: str | None = None,
        button_title: str | None = None,
    ) -> dict[str, Any]:
        """
        Send an Instagram Direct Message or Private Reply to a comment.
        Uses live Meta Graph API if credentials are present, else simulates.
        """
        if not self.is_live:
            logger.info("Meta Graph API not configured: simulated DM to %s: %s", recipient_id, message)
            return {
                "status": "simulated",
                "recipient_id": recipient_id,
                "message": message,
                "button": {"url": button_url, "title": button_title} if button_url else None,
                "mode": "mock",
            }

        url = f"{self.base_url}/{self.account_id}/messages"
        headers = {"Authorization": f"Bearer {self.access_token}", "Content-Type": "application/json"}

        # Format recipient: can be IG user ID or comment_id for private reply
        recipient: dict[str, str] = {"comment_id": comment_id} if comment_id else {"id": recipient_id}

        # Build message payload
        if button_url and button_title:
            msg_payload = {
                "attachment": {
                    "type": "template",
                    "payload": {
                        "template_type": "button",
                        "text": message,
                        "buttons": [
                            {
                                "type": "web_url",
                                "url": button_url,
                                "title": button_title,
                            }
                        ],
                    },
                }
            }
        else:
            msg_payload = {"text": message}

        payload = {"recipient": recipient, "message": msg_payload}

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return {"status": "sent", "response": data, "mode": "live"}
        except httpx.HTTPError as err:
            logger.error("Failed to send Instagram DM via Graph API: %s", err)
            return {"status": "error", "error": str(err), "mode": "live"}

    def reply_to_comment(self, comment_id: str, reply_text: str) -> dict[str, Any]:
        """Post a public comment reply to boost post reach and alert the user."""
        if not self.is_live:
            logger.info("Meta Graph API not configured: simulated comment reply to %s: %s", comment_id, reply_text)
            return {
                "status": "simulated",
                "comment_id": comment_id,
                "reply_text": reply_text,
                "mode": "mock",
            }

        url = f"{self.base_url}/{comment_id}/replies"
        headers = {"Authorization": f"Bearer {self.access_token}", "Content-Type": "application/json"}
        payload = {"message": reply_text}

        try:
            with httpx.Client(timeout=10.0) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return {"status": "sent", "response": data, "mode": "live"}
        except httpx.HTTPError as err:
            logger.error("Failed to post public comment reply: %s", err)
            return {"status": "error", "error": str(err), "mode": "live"}


def parse_meta_webhook(data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Parses incoming Meta Instagram Webhook payload and extracts normalized events.
    Supports comments, story mentions/replies, and direct messages.
    """
    events: list[dict[str, Any]] = []

    # Check if this is a standard Meta webhook payload
    if data.get("object") == "instagram" and "entry" in data:
        for entry in data.get("entry", []):
            # Parse 'changes' (comments, mentions)
            for change in entry.get("changes", []):
                field = change.get("field")
                value = change.get("value", {})
                if field == "comments":
                    from_user = value.get("from", {})
                    events.append({
                        "username": from_user.get("username", "unknown"),
                        "user_id": from_user.get("id"),
                        "comment": value.get("text", ""),
                        "comment_id": value.get("id"),
                        "post_id": value.get("media", {}).get("id"),
                        "trigger_type": "comment",
                    })

            # Parse 'messaging' (DMs, story replies)
            for msg_event in entry.get("messaging", []):
                sender = msg_event.get("sender", {})
                msg = msg_event.get("message", {})
                if "text" in msg:
                    events.append({
                        "username": sender.get("username") or f"user_{sender.get('id', 'anon')}",
                        "user_id": sender.get("id"),
                        "comment": msg.get("text", ""),
                        "comment_id": None,
                        "post_id": None,
                        "trigger_type": "dm",
                    })

    # Normalized direct test payload fallback (e.g. {"username": "anika", "comment": "guide"})
    elif "username" in data and "comment" in data:
        events.append({
            "username": data["username"],
            "user_id": data.get("user_id"),
            "comment": data["comment"],
            "comment_id": data.get("comment_id"),
            "post_id": data.get("post_id"),
            "trigger_type": data.get("trigger_type", "comment"),
        })

    return events
