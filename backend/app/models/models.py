import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class TimestampedModel:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class InstagramAccount(TimestampedModel, Base):
    __tablename__ = "instagram_accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    instagram_user_id: Mapped[str] = mapped_column(String(100), unique=True)
    page_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_connected: Mapped[bool] = mapped_column(Boolean, default=False)
    access_token_preview: Mapped[str | None] = mapped_column(String(20), nullable=True)


class Automation(TimestampedModel, Base):
    __tablename__ = "automations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    trigger_type: Mapped[str] = mapped_column(String(30), default="comment")  # comment, post_comment, story_reply, dm
    post_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    keyword: Mapped[str] = mapped_column(String(80), index=True)
    match_type: Mapped[str] = mapped_column(String(20), default="contains")  # contains, exact, starts_with
    dm_template: Mapped[str] = mapped_column(Text)
    message_variations: Mapped[str] = mapped_column(Text, default="[]")  # JSON array string of alternate DM variations
    auto_reply_comment: Mapped[str | None] = mapped_column(Text, nullable=True)  # Public comment reply
    action_button_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    action_button_title: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tag: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    messages_sent: Mapped[int] = mapped_column(Integer, default=0)
    comments_replied: Mapped[int] = mapped_column(Integer, default=0)
    cooldown_hours: Mapped[int] = mapped_column(Integer, default=24)
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    ai_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)


class Lead(TimestampedModel, Base):
    __tablename__ = "leads"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    instagram_username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    instagram_user_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    profile_picture_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    comment: Mapped[str] = mapped_column(Text)
    keyword: Mapped[str] = mapped_column(String(80))
    post_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    comment_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="new")  # new, contacted, replied, converted, archived
    tags: Mapped[str] = mapped_column(String(250), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    automation_id: Mapped[str | None] = mapped_column(ForeignKey("automations.id"), nullable=True)
    dms_sent_count: Mapped[int] = mapped_column(Integer, default=1)
    last_dm_sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ActivityLog(TimestampedModel, Base):
    __tablename__ = "activity_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_type: Mapped[str] = mapped_column(String(50))  # comment_received, dm_sent, comment_replied, simulation, rate_limited, error
    username: Mapped[str] = mapped_column(String(100))
    automation_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    details: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="success")  # success, warning, error, simulated
