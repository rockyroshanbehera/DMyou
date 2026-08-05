# DMyou architecture

## Current MVP scope

The public Next.js application and creator dashboard live in `frontend/`. `backend/` contains a FastAPI API, SQLAlchemy models, keyword automation service, webhook controller, and Celery worker boundary. Docker Compose starts PostgreSQL, Redis, the API, and the worker together.

## Planned production flow

1. A creator authenticates through Clerk and connects an Instagram professional account through Meta OAuth.
2. Meta sends comment events to a verified FastAPI webhook.
3. The API validates the event, persists it, and schedules automation evaluation through Celery and Redis.
4. A worker matches active rules, sends permitted DMs through the Graph API, and stores the contact and analytics event in PostgreSQL.
5. The Next.js dashboard reads scoped API data and presents leads, automation health, and analytics.

Tokens will be encrypted at rest; passwords are never collected by DMyou.

## Integration boundary

The included webhook endpoint accepts normalized comment payloads so the automation pipeline can be exercised locally. Before Meta production approval, add a verify token, validate the `X-Hub-Signature-256` header using `META_APP_SECRET`, map Graph webhook payloads into the normalized schema, and replace the worker placeholder with a Graph API sender. Clerk and Razorpay also require their live credentials and server-side verification before enabling customer access.
