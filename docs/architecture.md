# DMyou Architecture

## System Overview

DMyou is structured into two main tiers:
1. **Frontend Studio (`frontend/`)**: Next.js 16 (App Router), React 19, TypeScript, and Tailwind CSS. Provides creator onboarding, an interactive visual trigger simulator, automation flow builder, lead CRM table, and real-time activity log streams.
2. **Backend Engine (`backend/`)**: FastAPI, SQLAlchemy 2.0, Pydantic v2, PostgreSQL/SQLite, Redis, and Celery. Handles webhook ingestion, signature validation, rule evaluation, variable interpolation, anti-spam rate limiting, and Instagram Graph API dispatch.

---

## Event Ingestion & Execution Pipeline

```text
Incoming Event (Meta Webhook or Simulator)
                      │
                      ▼
┌──────────────────────────────────────────────┐
│  FastAPI Controller (/webhooks/instagram)    │
│  - X-Hub-Signature-256 HMAC verification     │
│  - Parse comments, mentions, story replies   │
└─────────────────────┬────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────┐
│  Automation Matching Engine                  │
│  - Match keyword (contains, exact, starts)   │
│  - Filter post_id or trigger_type            │
│  - Check per-user anti-spam cooldown         │
└─────────────────────┬────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────┐
│  Message Interpolation & Variation Selector  │
│  - Replace {{username}}, {{first_name}}      │
│  - Rotate anti-spam text variations          │
│  - Prepare public comment reply (if enabled) │
└─────────────────────┬────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────┐
│  Instagram Graph API Dispatcher / Worker     │
│  - Private DM / Reply via /v21.0/messages    │
│  - Public comment reply via /v21.0/replies   │
│  - Sandbox simulation fallback in dev mode   │
└─────────────────────┬────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────┐
│  Persistence & Audit Trail                   │
│  - Store/Update Lead in Database             │
│  - Record ActivityLog event                  │
│  - Increment messages_sent counters          │
└──────────────────────────────────────────────┘
```

---

## Security & Anti-Spam Architecture

- **HMAC SHA-256 Webhook Verification**: Ensures all incoming webhook events originate from Meta.
- **Spin-Syntax Variations**: Multiple message templates avoid sending identical strings repeatedly, preventing Instagram spam filters from flagging accounts.
- **Per-User Cooldown**: Blocks redundant DMs to the same user within configurable timeframes (default: 24h).
- **Celery Rate-Limiting Jitter**: Applies slight variable delays before outbound message calls to mimic human conversation pacing.
