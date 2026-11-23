# Instagram Graph API & Webhook Integration Guide

This guide covers connecting DMyou to Meta's official Instagram Graph API for live direct messaging and comment automation.

---

## 1. Zero-Friction Sandbox / Simulator Mode (Local Development)

By default, if you do not set Meta credentials in `.env`, DMyou runs in **Sandbox Simulator Mode**:
- All webhooks accept both Meta Graph webhook payloads and standard normalized JSON payloads.
- Outgoing DMs and public comment replies are safely simulated, logged to the SQLite/Postgres database, and viewable in the creator dashboard.
- You can test any trigger flow interactively using the **Test Simulator** tab on `http://localhost:3000/dashboard` or via `POST /api/v1/simulate/trigger`.

---

## 2. Meta Developer App Setup (Production)

To connect a live Instagram Professional (Creator or Business) account:

### Step 1: Create a Meta App
1. Go to [Meta for Developers](https://developers.facebook.com/).
2. Click **My Apps** > **Create App**.
3. Select **Other** as the use case, then choose **Business**.
4. Set your App Display Name (e.g. `DMyou Automation`).

### Step 2: Add Instagram Graph API
1. On your App Dashboard, find **Instagram** and click **Set Up**.
2. Connect your Facebook Page that is linked to your Instagram Professional Account.
3. Request / add the following permissions in **App Review & Permissions**:
   - `instagram_basic`: Read profile information.
   - `instagram_manage_messages`: Send and receive Instagram Direct Messages.
   - `instagram_manage_comments`: Read and reply to comments on posts and Reels.
   - `pages_manage_metadata`: Subscribe webhooks for the linked Facebook Page.

### Step 3: Configure Webhooks
1. In the left sidebar, navigate to **Webhooks**.
2. Select **Instagram** from the dropdown.
3. Click **Subscribe to this object**.
4. Set:
   - **Callback URL**: `https://your-domain.com/api/v1/webhooks/instagram` (or your ngrok URL for local development: `https://xxxx.ngrok-free.app/api/v1/webhooks/instagram`).
   - **Verify Token**: The value matching `META_VERIFY_TOKEN` in your `.env` (default: `dmyou_secure_verify_token`).
5. Subscribe to fields:
   - `comments`
   - `messages`
   - `messaging_postbacks`

### Step 4: Environment Variables
Add your live credentials to `.env`:
```env
META_APP_ID=your_app_id
META_APP_SECRET=your_app_secret
META_VERIFY_TOKEN=dmyou_secure_verify_token
META_PAGE_ACCESS_TOKEN=EAAB...your_long_lived_page_token
INSTAGRAM_ACCOUNT_ID=178414...your_instagram_business_account_id
```

---

## 3. Features & Safeguards

### Anti-Spam & Action Block Protection
- **Multi-variation Message Spinning**: Define multiple DM templates per rule. DMyou randomly rotates between them to avoid repetitive text triggers.
- **Per-User Cooldown**: Configurable cooldown window (default: 24 hours). If a follower posts 10 comments with the same keyword, they only receive one automated DM.
- **Natural Typing Jitter**: Background Celery worker applies slight randomized delays before sending DMs.

### Public Comment Reply
- DMyou can automatically post a public reply under triggering comments (e.g. *"Check your DMs! 🚀"*). This notifies the user to check their message requests and dramatically increases algorithmic post engagement.

### Template Variables
You can use dynamic placeholders in your DM and comment reply templates:
- `{{username}}`: User's Instagram handle (e.g. `@anika`)
- `{{first_name}}`: Cleaned first name (e.g. `Anika`)
- `{{keyword}}`: The matched keyword (e.g. `GUIDE`)
- `{{comment}}`: Original comment text
