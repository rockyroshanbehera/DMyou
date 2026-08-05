from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models.models import Automation, Lead
from app.schemas.schemas import DashboardStats, WebhookComment


def process_comment(db: Session, event: WebhookComment) -> Lead | None:
    """Match an active keyword and persist one lead per Instagram account."""
    statement = select(Automation).where(Automation.is_active.is_(True))
    automations = db.scalars(statement).all()
    normalized_comment = event.comment.casefold()
    automation = next((item for item in automations if item.keyword.casefold() in normalized_comment), None)
    if automation is None:
        return None

    lead = db.scalar(select(Lead).where(Lead.instagram_username == event.username))
    if lead is None:
        lead = Lead(
            instagram_username=event.username,
            comment=event.comment,
            keyword=automation.keyword,
            tags=automation.tag or "",
            automation_id=automation.id,
        )
        db.add(lead)
    else:
        lead.comment = event.comment
        lead.keyword = automation.keyword
        lead.automation_id = automation.id
    automation.messages_sent += 1
    db.commit()
    db.refresh(lead)
    return lead


def dashboard_stats(db: Session) -> DashboardStats:
    total_leads = db.scalar(select(func.count()).select_from(Lead)) or 0
    messages_sent = db.scalar(select(func.coalesce(func.sum(Automation.messages_sent), 0))) or 0
    active = db.scalar(select(func.count()).select_from(Automation).where(Automation.is_active.is_(True))) or 0
    conversion = round((total_leads / messages_sent) * 100, 1) if messages_sent else 0
    return DashboardStats(total_leads=total_leads, messages_sent=messages_sent, active_automations=active, conversion_rate=conversion)
