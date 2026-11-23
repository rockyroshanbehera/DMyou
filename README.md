# DMyou

DMyou is an intelligent, high-converting Instagram DM automation platform built for creators, coaches, and businesses.

Turn comments, story replies, and engagement into qualified leads, automated conversations, and sales pipelines — with built-in anti-spam safeguards and CRM tracking.

---

## Key Features

- **Multi-Trigger Automation**: Trigger automated replies from comments on all posts, specific Reels, story replies, or direct message keywords.
- **Dynamic Variable Interpolation**: Inject dynamic variables (`{{username}}`, `{{first_name}}`, `{{keyword}}`) into your direct messages.
- **Anti-Spam & Action Block Protection**:
  - Message spinning: configure multiple alternate DM variations to avoid repetitive spam flags.
  - Per-user cooldown period (e.g. 24 hours).
  - Randomized delivery jitter to mimic human response timing.
- **Public Comment Boost**: Automatically post public comment replies (e.g. *"Check your DMs! 🚀"*) to amplify Instagram algorithmic reach.
- **Interactive Event Simulator**: Built-in visual simulator in the creator dashboard to test triggers and verify DM copies in real time without needing live Instagram test posts.
- **Lead CRM & One-Click CSV Export**: Manage leads, update sales funnel statuses (`new`, `contacted`, `converted`, `archived`), filter by keyword/tag, and export full contact lists.
- **Official Meta Graph API + Local Sandbox Mode**: Operates seamlessly in zero-friction simulation mode out of the box, with full support for Meta Webhook verification (`X-Hub-Signature-256`, `hub.verify_token`) when configured with production credentials.

---

## Local Development

```powershell
# 1. Create .env from .env.example
Copy-Item .env.example .env

# 2. Start the FastAPI backend, PostgreSQL, Redis, and Celery worker
docker compose up --build

# 3. In a second terminal, start the Next.js creator dashboard
cd frontend
npm.cmd install
npm.cmd run dev
```

Open [http://localhost:3000](http://localhost:3000) for the landing page or [http://localhost:3000/dashboard](http://localhost:3000/dashboard) for the creator studio.

---

## API Endpoints

- `GET /api/v1/health`: Service health check.
- `GET /api/v1/dashboard`: Live stats, DM counts, active automations, and recent activity logs.
- `GET /api/v1/automations`: List all automation rules.
- `POST /api/v1/automations`: Create an automation rule (triggers, keywords, variations, public reply).
- `PATCH /api/v1/automations/{id}`: Update or toggle an automation.
- `DELETE /api/v1/automations/{id}`: Delete an automation.
- `GET /api/v1/leads`: Filter and search leads by keyword, status, or username.
- `GET /api/v1/leads/export/csv`: Download leads as CSV.
- `PATCH /api/v1/leads/{id}`: Update lead status, tags, and notes.
- `DELETE /api/v1/leads/{id}`: Delete a lead.
- `GET /api/v1/webhooks/instagram`: Meta webhook challenge verification (`hub.challenge`).
- `POST /api/v1/webhooks/instagram`: Meta event ingestion with `X-Hub-Signature-256` validation and normalized fallback.
- `POST /api/v1/simulate/trigger`: Dry-run simulation of any comment or DM trigger.
- `POST /api/v1/ai/templates`: Generate AI-crafted DM copies and comment replies.
- `GET /api/v1/instagram/status`: Account connection and webhook setup info.

See [docs/instagram_setup.md](file:///C:/Users/rocky/.gemini/antigravity/scratch/DMyou/docs/instagram_setup.md) for Meta Developer App setup instructions.
