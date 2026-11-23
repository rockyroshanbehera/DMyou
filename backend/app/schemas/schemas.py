import json
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator


class AutomationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    trigger_type: str = Field(default="comment", max_length=30)
    post_id: str | None = Field(default=None, max_length=100)
    keyword: str = Field(min_length=1, max_length=80)
    match_type: str = Field(default="contains", max_length=20)
    dm_template: str = Field(min_length=1, max_length=1500)
    message_variations: list[str] = Field(default_factory=list)
    auto_reply_comment: str | None = Field(default=None, max_length=500)
    action_button_url: str | None = Field(default=None, max_length=500)
    action_button_title: str | None = Field(default=None, max_length=80)
    tag: str | None = Field(default=None, max_length=50)
    cooldown_hours: int = Field(default=24, ge=0, le=720)
    ai_enabled: bool = False
    ai_prompt: str | None = Field(default=None, max_length=1000)


class AutomationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    trigger_type: str | None = Field(default=None, max_length=30)
    post_id: str | None = Field(default=None, max_length=100)
    keyword: str | None = Field(default=None, min_length=1, max_length=80)
    match_type: str | None = Field(default=None, max_length=20)
    dm_template: str | None = Field(default=None, min_length=1, max_length=1500)
    message_variations: list[str] | None = None
    auto_reply_comment: str | None = Field(default=None, max_length=500)
    action_button_url: str | None = Field(default=None, max_length=500)
    action_button_title: str | None = Field(default=None, max_length=80)
    tag: str | None = Field(default=None, max_length=50)
    is_active: bool | None = None
    cooldown_hours: int | None = Field(default=None, ge=0, le=720)
    ai_enabled: bool | None = None
    ai_prompt: str | None = Field(default=None, max_length=1000)


class AutomationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    trigger_type: str
    post_id: str | None
    keyword: str
    match_type: str
    dm_template: str
    message_variations: list[str] = Field(default_factory=list)
    auto_reply_comment: str | None
    action_button_url: str | None
    action_button_title: str | None
    tag: str | None
    is_active: bool
    messages_sent: int
    comments_replied: int
    cooldown_hours: int
    ai_enabled: bool
    ai_prompt: str | None
    created_at: datetime

    @field_validator("message_variations", mode="before")
    @classmethod
    def parse_variations(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, list) else []
            except Exception:
                return []
        if isinstance(value, list):
            return value
        return []


class LeadUpdate(BaseModel):
    status: str | None = Field(default=None, max_length=30)
    tags: str | None = Field(default=None, max_length=250)
    notes: str | None = Field(default=None, max_length=5000)


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    instagram_username: str
    instagram_user_id: str | None
    profile_picture_url: str | None
    comment: str
    keyword: str
    post_id: str | None
    comment_id: str | None
    status: str
    tags: str
    notes: str
    automation_id: str | None
    dms_sent_count: int
    last_dm_sent_at: datetime
    created_at: datetime


class ActivityLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    event_type: str
    username: str
    automation_name: str | None
    details: str
    status: str
    created_at: datetime


class WebhookComment(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    comment: str = Field(min_length=1, max_length=2000)
    user_id: str | None = None
    post_id: str | None = None
    comment_id: str | None = None


class SimulateRequest(BaseModel):
    username: str = Field(default="test_creator", min_length=1, max_length=100)
    comment: str = Field(min_length=1, max_length=2000)
    trigger_type: str = Field(default="comment", max_length=30)
    post_id: str | None = None


class SimulateResult(BaseModel):
    matched: bool
    automation_id: str | None = None
    automation_name: str | None = None
    keyword_matched: str | None = None
    dm_sent_preview: str | None = None
    comment_reply_preview: str | None = None
    cooldown_active: bool = False
    lead_id: str | None = None
    action_button: dict[str, str] | None = None
    status_message: str


class DashboardStats(BaseModel):
    total_leads: int
    messages_sent: int
    comments_replied: int
    active_automations: int
    conversion_rate: float
    recent_activity: list[ActivityLogOut] = Field(default_factory=list)


class InstagramStatusOut(BaseModel):
    is_connected: bool
    username: str | None
    account_id: str | None
    webhook_url: str
    verify_token: str
    simulation_mode: bool


class InstagramConnectRequest(BaseModel):
    username: str = Field(min_length=2, max_length=100)
    instagram_user_id: str = Field(min_length=2, max_length=100)
    access_token: str | None = None
    page_id: str | None = None


class AITemplateRequest(BaseModel):
    niche: str = Field(default="Fitness & Health", max_length=100)
    lead_magnet_topic: str = Field(default="Workout split guide", max_length=200)
    keyword: str = Field(default="WORKOUT", max_length=50)


class AITemplateResponse(BaseModel):
    keyword: str
    dm_templates: list[str]
    comment_replies: list[str]
