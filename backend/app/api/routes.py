import json
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import ActivityLog, Automation, InstagramAccount, Lead
from app.schemas.schemas import (
    AITemplateRequest,
    AITemplateResponse,
    ActivityLogOut,
    AutomationCreate,
    AutomationOut,
    AutomationUpdate,
    DashboardStats,
    InstagramConnectRequest,
    InstagramStatusOut,
    LeadOut,
    LeadUpdate,
    SimulateRequest,
    SimulateResult,
    WebhookComment,
)
from app.services.automation_service import (
    dashboard_stats,
    export_leads_csv,
    generate_ai_templates,
    process_event,
    simulate_comment_flow,
)
from app.services.instagram_client import InstagramGraphClient, parse_meta_webhook

router = APIRouter()
settings = get_settings()
ig_client = InstagramGraphClient()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard(db: Session = Depends(get_db)) -> DashboardStats:
    return dashboard_stats(db)


# ---------------------------------------------------------
# Automations Endpoints
# ---------------------------------------------------------

@router.get("/automations", response_model=list[AutomationOut])
def list_automations(db: Session = Depends(get_db)) -> list[Automation]:
    return list(db.scalars(select(Automation).order_by(Automation.created_at.desc())).all())


@router.post("/automations", response_model=AutomationOut, status_code=201)
def create_automation(payload: AutomationCreate, db: Session = Depends(get_db)) -> Automation:
    data = payload.model_dump()
    # Serialize message_variations list to JSON string for database storage
    variations = data.pop("message_variations", [])
    data["message_variations"] = json.dumps(variations)
    data["keyword"] = payload.keyword.strip()

    automation = Automation(**data)
    db.add(automation)
    db.commit()
    db.refresh(automation)
    return automation


@router.get("/automations/{automation_id}", response_model=AutomationOut)
def get_automation(automation_id: str, db: Session = Depends(get_db)) -> Automation:
    automation = db.get(Automation, automation_id)
    if automation is None:
        raise HTTPException(status_code=404, detail="Automation not found")
    return automation


@router.patch("/automations/{automation_id}", response_model=AutomationOut)
def update_automation(automation_id: str, payload: AutomationUpdate, db: Session = Depends(get_db)) -> Automation:
    automation = db.get(Automation, automation_id)
    if automation is None:
        raise HTTPException(status_code=404, detail="Automation not found")

    update_dict = payload.model_dump(exclude_unset=True)
    if "message_variations" in update_dict and update_dict["message_variations"] is not None:
        update_dict["message_variations"] = json.dumps(update_dict["message_variations"])
    if "keyword" in update_dict and update_dict["keyword"] is not None:
        update_dict["keyword"] = update_dict["keyword"].strip()

    for key, value in update_dict.items():
        setattr(automation, key, value)

    db.commit()
    db.refresh(automation)
    return automation


@router.delete("/automations/{automation_id}")
def delete_automation(automation_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    automation = db.get(Automation, automation_id)
    if automation is None:
        raise HTTPException(status_code=404, detail="Automation not found")
    db.delete(automation)
    db.commit()
    return {"message": "Automation deleted successfully", "id": automation_id}


# ---------------------------------------------------------
# Leads Endpoints
# ---------------------------------------------------------

@router.get("/leads", response_model=list[LeadOut])
def list_leads(
    q: str | None = Query(default=None, description="Search username or comment"),
    status: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Lead]:
    statement = select(Lead).order_by(Lead.created_at.desc())
    if status:
        statement = statement.where(Lead.status == status)
    if keyword:
        statement = statement.where(Lead.keyword == keyword)
    if q:
        search_pattern = f"%{q}%"
        statement = statement.where(
            or_(
                Lead.instagram_username.ilike(search_pattern),
                Lead.comment.ilike(search_pattern),
                Lead.tags.ilike(search_pattern),
            )
        )
    return list(db.scalars(statement).all())


@router.get("/leads/export/csv")
def export_leads(db: Session = Depends(get_db)) -> Response:
    csv_data = export_leads_csv(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=dmyou_leads.csv"},
    )


@router.get("/leads/{lead_id}", response_model=LeadOut)
def get_lead(lead_id: str, db: Session = Depends(get_db)) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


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


@router.delete("/leads/{lead_id}")
def delete_lead(lead_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    db.delete(lead)
    db.commit()
    return {"message": "Lead deleted successfully", "id": lead_id}


# ---------------------------------------------------------
# Instagram Webhooks & Simulator
# ---------------------------------------------------------

@router.get("/webhooks/instagram")
def verify_webhook(request: Request) -> Response:
    """Meta Webhook Challenge Verification."""
    params = request.query_params
    mode = params.get("hub.mode")
    verify_token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe":
        if verify_token == settings.meta_verify_token:
            return Response(content=challenge, media_type="text/plain")
        raise HTTPException(status_code=403, detail="Verification token mismatch")
    raise HTTPException(status_code=400, detail="Invalid verification request")


@router.post("/webhooks/instagram")
async def receive_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Ingest Instagram events: supports raw Meta Webhooks and normalized test payloads."""
    body_bytes = await request.body()

    # Verify signature if secret configured
    if not ig_client.verify_signature(body_bytes, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Signature verification failed")

    try:
        data = json.loads(body_bytes.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    events = parse_meta_webhook(data)
    results = []
    for ev in events:
        lead = process_event(db, ev)
        results.append({"username": ev.get("username"), "status": "processed" if lead else "no_match"})

    return {"status": "ok", "events_count": len(events), "results": results}


@router.post("/simulate/trigger", response_model=SimulateResult)
def simulate_trigger(payload: SimulateRequest, db: Session = Depends(get_db)) -> SimulateResult:
    """Test any comment or message against active automations with full pipeline preview."""
    return simulate_comment_flow(db, payload)


# ---------------------------------------------------------
# AI Copywriting & Helpers
# ---------------------------------------------------------

@router.post("/ai/templates", response_model=AITemplateResponse)
def get_ai_templates(payload: AITemplateRequest) -> AITemplateResponse:
    """Generate high-converting DM copies and comment replies for your niche."""
    return generate_ai_templates(payload)


# ---------------------------------------------------------
# Activity Logs
# ---------------------------------------------------------

@router.get("/logs", response_model=list[ActivityLogOut])
def get_activity_logs(limit: int = Query(default=25, ge=1, le=100), db: Session = Depends(get_db)) -> list[ActivityLog]:
    return list(db.scalars(select(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit)).all())


# ---------------------------------------------------------
# Instagram Account & Connection Status
# ---------------------------------------------------------

@router.get("/instagram/status", response_model=InstagramStatusOut)
def get_instagram_status(db: Session = Depends(get_db)) -> InstagramStatusOut:
    account = db.scalar(select(InstagramAccount).where(InstagramAccount.is_connected.is_(True)))
    return InstagramStatusOut(
        is_connected=bool(account and account.is_connected),
        username=account.username if account else None,
        account_id=account.instagram_user_id if account else None,
        webhook_url=f"{settings.frontend_origin.replace(':3000', ':8000')}/api/v1/webhooks/instagram",
        verify_token=settings.meta_verify_token,
        simulation_mode=not ig_client.is_live,
    )


@router.post("/instagram/connect")
def connect_instagram(payload: InstagramConnectRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    account = db.scalar(select(InstagramAccount).where(InstagramAccount.username == payload.username))
    if account is None:
        account = InstagramAccount(
            username=payload.username,
            instagram_user_id=payload.instagram_user_id,
            page_id=payload.page_id,
            is_connected=True,
            access_token_preview=payload.access_token[:8] if payload.access_token else "mock_token",
        )
        db.add(account)
    else:
        account.instagram_user_id = payload.instagram_user_id
        account.page_id = payload.page_id or account.page_id
        account.is_connected = True
        if payload.access_token:
            account.access_token_preview = payload.access_token[:8]

    db.commit()
    return {"message": "Instagram account connected successfully", "username": account.username}


@router.post("/instagram/disconnect")
def disconnect_instagram(db: Session = Depends(get_db)) -> dict[str, str]:
    accounts = list(db.scalars(select(InstagramAccount)).all())
    for acc in accounts:
        acc.is_connected = False
    db.commit()
    return {"message": "Instagram disconnected"}
