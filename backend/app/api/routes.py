from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.models import Automation, Lead
from app.schemas.schemas import AutomationCreate, AutomationOut, AutomationUpdate, DashboardStats, LeadOut, LeadUpdate, WebhookComment
from app.services.automation_service import dashboard_stats, process_comment

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard(db: Session = Depends(get_db)) -> DashboardStats:
    return dashboard_stats(db)


@router.get("/automations", response_model=list[AutomationOut])
def list_automations(db: Session = Depends(get_db)) -> list[Automation]:
    return list(db.scalars(select(Automation).order_by(Automation.created_at.desc())).all())


@router.post("/automations", response_model=AutomationOut, status_code=201)
def create_automation(payload: AutomationCreate, db: Session = Depends(get_db)) -> Automation:
    automation = Automation(**payload.model_dump(), keyword=payload.keyword.strip())
    db.add(automation)
    db.commit()
    db.refresh(automation)
    return automation


@router.patch("/automations/{automation_id}", response_model=AutomationOut)
def update_automation(automation_id: str, payload: AutomationUpdate, db: Session = Depends(get_db)) -> Automation:
    automation = db.get(Automation, automation_id)
    if automation is None:
        raise HTTPException(status_code=404, detail="Automation not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(automation, key, value)
    db.commit()
    db.refresh(automation)
    return automation


@router.get("/leads", response_model=list[LeadOut])
def list_leads(status: str | None = Query(default=None), db: Session = Depends(get_db)) -> list[Lead]:
    statement = select(Lead).order_by(Lead.created_at.desc())
    if status:
        statement = statement.where(Lead.status == status)
    return list(db.scalars(statement).all())


@router.patch("/leads/{lead_id}", response_model=LeadOut)
def update_lead(lead_id: str, payload: LeadUpdate, db: Session = Depends(get_db)) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(lead, key, value)
    db.commit()
    db.refresh(lead)
    return lead


@router.get("/webhooks/instagram")
def verify_webhook(request: Request) -> str:
    params = request.query_params
    if params.get("hub.mode") == "subscribe" and params.get("hub.challenge"):
        return params["hub.challenge"]
    raise HTTPException(status_code=403, detail="Webhook verification failed")


@router.post("/webhooks/instagram", response_model=LeadOut | None)
def receive_comment(payload: WebhookComment, db: Session = Depends(get_db)) -> Lead | None:
    # The Meta adapter will validate X-Hub-Signature-256 before mapping Graph events to this schema.
    return process_comment(db, payload)
