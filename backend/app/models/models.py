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
    is_connected: Mapped[bool] = mapped_column(Boolean, default=False)


class Automation(TimestampedModel, Base):
    __tablename__ = "automations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    keyword: Mapped[str] = mapped_column(String(80), index=True)
    dm_template: Mapped[str] = mapped_column(Text)
    tag: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    messages_sent: Mapped[int] = mapped_column(Integer, default=0)


class Lead(TimestampedModel, Base):
    __tablename__ = "leads"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    instagram_username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    profile_picture_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    comment: Mapped[str] = mapped_column(Text)
    keyword: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), default="new")
    tags: Mapped[str] = mapped_column(String(250), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    automation_id: Mapped[str | None] = mapped_column(ForeignKey("automations.id"), nullable=True)
