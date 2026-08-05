# DMyou

DMyou is an AI-powered Instagram DM automation platform for creators and businesses.

## Milestone 1

This repository contains a full-stack MVP: a Next.js public site and creator dashboard, plus a FastAPI API for automations, leads, analytics, and Instagram webhook ingestion. PostgreSQL and Redis/Celery are wired for container deployment.

## Local development

```powershell
# Create .env from .env.example, then start the API, database, Redis, and worker.
Copy-Item .env.example .env
docker compose up --build

# In a second terminal, start the Next.js app.
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:3000`.

## Repository layout

```text
frontend/  Next.js public application and creator dashboard
backend/   FastAPI service, automation engine, and worker
docs/      Architecture and product documentation
design/    Design-system source material
assets/    Shared visual assets
```

## Local API

`POST /api/v1/automations` creates an automation rule. `POST /api/v1/webhooks/instagram` accepts a normalized comment payload such as `{"username":"maya","comment":"Guide please"}`. If an active keyword matches, DMyou stores the lead and increments its message counter.

For production, place Clerk authentication, Meta signature verification/token exchange, and the real Graph API sender behind their respective environment variables before exposing the API publicly.
