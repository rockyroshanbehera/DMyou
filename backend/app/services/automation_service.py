import csv
import io
import json
import random
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.models import ActivityLog, Automation, Lead
from app.schemas.schemas import (
    AITemplateRequest,
    AITemplateResponse,
    DashboardStats,
    SimulateRequest,
    SimulateResult,
)
from app.services.instagram_client import InstagramGraphClient

ig_client = InstagramGraphClient()


def clean_username(username: str) -> str:
    """Strip leading @ symbol and whitespace."""
    return username.lstrip("@").strip()


def extract_first_name(username: str) -> str:
    """Best-effort first name guess from username (e.g. anika.creates -> Anika)."""
    parts = re.split(r"[._\-0-9]+", username)
    clean_parts = [p for p in parts if p]
    if clean_parts:
        return clean_parts[0].capitalize()
    return "friend"


def interpolate_variables(template: str, username: str, keyword: str, comment: str) -> str:
    """Replace {{username}}, {{first_name}}, {{keyword}}, and {{comment}} with actual values."""
    first_name = extract_first_name(username)
    text = template.replace("{{username}}", f"@{username}")
    text = text.replace("{{first_name}}", first_name)
    text = text.replace("{{keyword}}", keyword)
    text = text.replace("{{comment}}", comment)
    return text


def select_message_text(automation: Automation) -> str:
    """Pick from primary template or message variations for anti-spam randomization."""
    variations: list[str] = []
    if automation.message_variations:
        try:
            parsed = json.loads(automation.message_variations)
            if isinstance(parsed, list):
                variations = [v.strip() for v in parsed if isinstance(v, str) and v.strip()]
        except Exception:
            pass

    pool = [automation.dm_template] + variations
    return random.choice(pool)


def is_in_cooldown(lead: Lead | None, automation: Automation) -> bool:
    """Check if lead already received an automated DM within the cooldown window."""
    if not lead or not lead.last_dm_sent_at or automation.cooldown_hours <= 0:
        return False

    now = datetime.now(timezone.utc)
    last_sent = lead.last_dm_sent_at
    if last_sent.tzinfo is None:
        last_sent = last_sent.replace(tzinfo=timezone.utc)

    cooldown_threshold = last_sent + timedelta(hours=automation.cooldown_hours)
    return now < cooldown_threshold


def match_automation(automations: list[Automation], text: str, trigger_type: str, post_id: str | None) -> Automation | None:
    """Find the best matching active automation rule."""
    normalized_text = text.casefold()

    for rule in automations:
        if not rule.is_active:
            continue

        # Check trigger type compatibility
        if rule.trigger_type != trigger_type and rule.trigger_type != "comment":
            continue

        # Check specific post filter if configured
        if rule.post_id and post_id and rule.post_id != post_id:
            continue

        kw = rule.keyword.casefold()

        if rule.match_type == "exact":
            # Match whole words or exact message
            words = re.findall(r"\b\w+\b", normalized_text)
            if kw in words or normalized_text.strip() == kw:
                return rule
        elif rule.match_type == "starts_with":
            if normalized_text.strip().startswith(kw):
                return rule
        else:  # 'contains'
            if kw in normalized_text:
                return rule

    return None


def process_event(db: Session, event: dict[str, Any]) -> Lead | None:
    """
    Core automation execution pipeline:
    1. Parse event details
    2. Match active automation
    3. Check user anti-spam cooldown
    4. Interpolate variables into message template & variations
    5. Dispatch Instagram Direct Message / Private Reply
    6. Post optional public comment reply
    7. Persist or update Lead and audit log
    """
    raw_username = event.get("username", "user")
    username = clean_username(raw_username)
    comment = event.get("comment", "")
    trigger_type = event.get("trigger_type", "comment")
    post_id = event.get("post_id")
    comment_id = event.get("comment_id")
    user_id = event.get("user_id")

    # Fetch active automations
    automations = list(db.scalars(select(Automation).where(Automation.is_active.is_(True))).all())
    automation = match_automation(automations, comment, trigger_type, post_id)

    if automation is None:
        return None

    # Check existing lead
    lead = db.scalar(select(Lead).where(Lead.instagram_username == username))

    # Check cooldown
    if is_in_cooldown(lead, automation):
        db.add(
            ActivityLog(
                event_type="rate_limited",
                username=username,
                automation_name=automation.name,
                details=f"Cooldown active ({automation.cooldown_hours}h). Skipped sending duplicate DM for '{comment}'.",
                status="warning",
            )
        )
        db.commit()
        return lead

    # Select and render DM text
    raw_template = select_message_text(automation)
    rendered_dm = interpolate_variables(raw_template, username, automation.keyword, comment)

    # Dispatch DM via Instagram Graph API or simulator
    dm_result = ig_client.send_direct_message(
        recipient_id=user_id or username,
        message=rendered_dm,
        comment_id=comment_id,
        button_url=automation.action_button_url,
        button_title=automation.action_button_title,
    )

    # Handle public comment reply if configured
    comment_reply_text = None
    if automation.auto_reply_comment and comment_id:
        comment_reply_text = interpolate_variables(
            automation.auto_reply_comment, username, automation.keyword, comment
        )
        ig_client.reply_to_comment(comment_id=comment_id, reply_text=comment_reply_text)
        automation.comments_replied += 1

    # Update automation message stats
    automation.messages_sent += 1

    # Persist or update lead
    now = datetime.now(timezone.utc)
    if lead is None:
        lead = Lead(
            instagram_username=username,
            instagram_user_id=user_id,
            comment=comment,
            keyword=automation.keyword,
            post_id=post_id,
            comment_id=comment_id,
            status="contacted",
            tags=automation.tag or "new-lead",
            notes=f"Triggered by rule '{automation.name}'",
            automation_id=automation.id,
            dms_sent_count=1,
            last_dm_sent_at=now,
        )
        db.add(lead)
    else:
        lead.comment = comment
        lead.keyword = automation.keyword
        lead.post_id = post_id or lead.post_id
        lead.comment_id = comment_id or lead.comment_id
        lead.automation_id = automation.id
        lead.dms_sent_count += 1
        lead.last_dm_sent_at = now
        lead.status = "contacted"
        if automation.tag and automation.tag not in lead.tags:
            lead.tags = f"{lead.tags}, {automation.tag}".strip(", ")

    # Record Activity Log
    db.add(
        ActivityLog(
            event_type="dm_sent",
            username=username,
            automation_name=automation.name,
            details=f"Sent DM: '{rendered_dm}'"
            + (f" | Public reply: '{comment_reply_text}'" if comment_reply_text else ""),
            status="success" if dm_result.get("mode") == "live" else "simulated",
        )
    )

    db.commit()
    db.refresh(lead)
    return lead


def simulate_comment_flow(db: Session, request: SimulateRequest) -> SimulateResult:
    """Interactive simulator to test automations without needing live Instagram events."""
    raw_username = request.username
    username = clean_username(raw_username)
    comment = request.comment
    trigger_type = request.trigger_type
    post_id = request.post_id

    automations = list(db.scalars(select(Automation).where(Automation.is_active.is_(True))).all())
    automation = match_automation(automations, comment, trigger_type, post_id)

    if not automation:
        return SimulateResult(
            matched=False,
            status_message=f"No active automation found matching comment: '{comment}'. Check keywords or active status.",
        )

    lead = db.scalar(select(Lead).where(Lead.instagram_username == username))
    in_cooldown = is_in_cooldown(lead, automation)

    raw_template = select_message_text(automation)
    rendered_dm = interpolate_variables(raw_template, username, automation.keyword, comment)

    rendered_reply = None
    if automation.auto_reply_comment:
        rendered_reply = interpolate_variables(
            automation.auto_reply_comment, username, automation.keyword, comment
        )

    action_btn = None
    if automation.action_button_url and automation.action_button_title:
        action_btn = {
            "title": automation.action_button_title,
            "url": automation.action_button_url,
        }

    status_msg = (
        f"Matched rule '{automation.name}'! "
        + ("(Cooldown warning: This user was contacted recently)" if in_cooldown else "DM ready for delivery.")
    )

    return SimulateResult(
        matched=True,
        automation_id=automation.id,
        automation_name=automation.name,
        keyword_matched=automation.keyword,
        dm_sent_preview=rendered_dm,
        comment_reply_preview=rendered_reply,
        cooldown_active=in_cooldown,
        lead_id=lead.id if lead else None,
        action_button=action_btn,
        status_message=status_msg,
    )


def dashboard_stats(db: Session) -> DashboardStats:
    """Calculate aggregated stats and recent activity."""
    total_leads = db.scalar(select(func.count()).select_from(Lead)) or 0
    messages_sent = db.scalar(select(func.coalesce(func.sum(Automation.messages_sent), 0))) or 0
    comments_replied = db.scalar(select(func.coalesce(func.sum(Automation.comments_replied), 0))) or 0
    active = db.scalar(select(func.count()).select_from(Automation).where(Automation.is_active.is_(True))) or 0
    conversion = round((total_leads / messages_sent) * 100, 1) if messages_sent else 0

    recent_logs = list(
        db.scalars(select(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(10)).all()
    )

    return DashboardStats(
        total_leads=total_leads,
        messages_sent=messages_sent,
        comments_replied=comments_replied,
        active_automations=active,
        conversion_rate=conversion,
        recent_activity=recent_logs,
    )


def export_leads_csv(db: Session) -> str:
    """Generate CSV string of leads."""
    leads = list(db.scalars(select(Lead).order_by(Lead.created_at.desc())).all())
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID",
        "Instagram Username",
        "Instagram User ID",
        "Keyword",
        "Status",
        "Tags",
        "Comment",
        "DMs Sent",
        "Last Contacted (UTC)",
        "Created At (UTC)",
        "Notes",
    ])
    for l in leads:
        writer.writerow([
            l.id,
            l.instagram_username,
            l.instagram_user_id or "",
            l.keyword,
            l.status,
            l.tags,
            l.comment,
            l.dms_sent_count,
            l.last_dm_sent_at.isoformat() if l.last_dm_sent_at else "",
            l.created_at.isoformat() if l.created_at else "",
            l.notes,
        ])
    return output.getvalue()


def generate_ai_templates(req: AITemplateRequest) -> AITemplateResponse:
    """Generates high-converting DM templates and comment replies tailored to niche."""
    kw = req.keyword.upper()
    topic = req.lead_magnet_topic

    dm_templates = [
        f"Hey {{{{first_name}}}}! 👋 Thanks for commenting '{kw}'! Here is your free {topic}: https://yourlink.com/guide - let me know if you have any questions!",
        f"Awesome to connect {{{{first_name}}}}! 🚀 As promised, here's the link to download the {topic}: https://yourlink.com/guide. Enjoy and stay awesome!",
        f"Hey {{{{username}}}}, I just sent over the {topic} you requested! You can access it right here: https://yourlink.com/guide. Check it out and let me know what you think! 💡",
    ]

    comment_replies = [
        "Just sent it to your DM! Check your inbox / message requests 🚀📩",
        f"Sent your way {{{{first_name}}}}! Check your DMs 📬✨",
        "Check your DM! The link is waiting for you 🎁👀",
    ]

    return AITemplateResponse(keyword=kw, dm_templates=dm_templates, comment_replies=comment_replies)
