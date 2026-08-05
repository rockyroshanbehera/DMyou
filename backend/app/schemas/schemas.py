from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class AutomationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    keyword: str = Field(min_length=1, max_length=80)
    dm_template: str = Field(min_length=1, max_length=1000)
    tag: str | None = Field(default=None, max_length=50)


class AutomationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    keyword: str | None = Field(default=None, min_length=1, max_length=80)
    dm_template: str | None = Field(default=None, min_length=1, max_length=1000)
    tag: str | None = Field(default=None, max_length=50)
    is_active: bool | None = None


class AutomationOut(AutomationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    is_active: bool
    messages_sent: int
    created_at: datetime


class LeadUpdate(BaseModel):
    status: str | None = Field(default=None, max_length=30)
    tags: str | None = Field(default=None, max_length=250)
    notes: str | None = Field(default=None, max_length=5000)


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    instagram_username: str
    comment: str
    keyword: str
    status: str
    tags: str
    notes: str
    created_at: datetime


class WebhookComment(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    comment: str = Field(min_length=1, max_length=2000)


class DashboardStats(BaseModel):
    total_leads: int
    messages_sent: int
    active_automations: int
    conversion_rate: float
