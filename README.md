# Inbox Pilot - AI-Powered Email Triage and Task Automation

Internlytic Technologies final project, AI Workflow Automation track.
This repository is a local-first implementation with n8n for orchestration, FastAPI for classification and state, SQLite, and a browser dashboard.

## Verified primary workflow: Gmail + GroqCloud + Google Sheets

This local-first implementation uses n8n for orchestration, FastAPI and SQLite for persistent processing state, and a responsive dashboard. The selected task destination is Google Sheets; Trello remains an optional adapter.

- Real integration: 4 synthetic workflow inputs (3 Sheets deliveries and 1 skipped); one controlled Gmail test delivered a fourth task. Duplicate replay did not add tasks.
- Groq model openai/gpt-oss-20b: 14/20 exact matches on first pass; 17/20 after retrying failed classifications. These are fixture results, not a production accuracy claim.
- After rebuild, the prompt-injection fixture was blocked. The invalid-date model response still failed validation safely; no new Sheet task was created.
- Deterministic mock evaluation: 20/20. GitHub Actions passed: 32 pytest cases (1 warning), mock evaluation 20/20, and JavaScript syntax check. [CI evidence](docs/github-ci-evidence.json).

See [project overview](docs/PROJECT_OVERVIEW.md), [test evidence](docs/TESTING.md), and the [Groq setup section](#groqcloud-variant-different-service-from-xais-grok). All integrations start in test mode; do not process unrelated inbox messages or expose private data.

## Quick start: existing Windows Docker setup

Open PowerShell in this repository and start Docker Desktop manually. Wait until its engine is ready.

```powershell
docker info
docker ps
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1 -Start
docker compose ps
```

This creates a private random key in .env if missing, rebuilds only this project's backend and starts it at http://localhost:8010. No n8n container or volume is created, deleted, restarted, or overwritten. The project's SQLite data persists in its dedicated Docker volume. In the browser, enter APP_API_KEY from the local .env file (do not share it). Use Test email to process a synthetic message; the mock provider and mock cards are explicitly labeled and do not contact external services.

API documentation: http://localhost:8010/docs. Health check: http://localhost:8010/api/health.

## Local Python alternative

Python 3.11 recommended; Python 3.12 is also compatible with the specified dependencies.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

The local database will be created in data/. Set AI_BASE_URL to http://localhost:11434 for a native Ollama installation when not using Docker.

## Connect the existing n8n container (only with your approval)

1. Launch the backend using Docker Compose and check its health.
2. Use docker ps to identify the **actual** existing n8n container name; do not guess.
3. Check the network with docker network ls. Compose creates internship-email-triage_default.
4. Attach the existing n8n container to our project network (non-destructive, but changes networking). Replace YOUR_EXISTING_N8N_CONTAINER below with the verified container name.
   
```powershell
docker network connect internship-email-triage_default YOUR_EXISTING_N8N_CONTAINER
```

5. Open the running n8n UI (usually http://localhost:5678; use the actual port) and import n8n/email-triage-groq-sheets.json for the primary variant (or n8n/email-triage.json for the optional Trello adapter). It is inactive by default.
6. Create a Header Auth credential in n8n using name X-API-Key and value APP_API_KEY from your .env. Assign it to both HTTP Request nodes. Internal URL is http://triage:8000. Do not put the key into the exported workflow or a repository.
7. Execute the workflow's Manual Test trigger while the backend is in mock mode. Verify three mock task results and the newsletter skipped. The sample IDs are fixed, so replays should not create duplicate cards.
8. Configure Gmail and real services only after testing. Activate the Gmail trigger only when authorized.

To undo the added network connection without affecting other networks:
```powershell
docker network disconnect internship-email-triage_default YOUR_EXISTING_N8N_CONTAINER
```

## Gmail OAuth setup

Use a dedicated test inbox where possible. In Google Cloud Console create/select a project, enable Gmail API, configure the Google OAuth consent screen (if in testing, add your test account), and create a web OAuth client. Copy the OAuth redirect URL shown on your installed n8n Gmail credential page into the authorized redirect URIs exactly. Enter client ID and secret directly into n8n's encrypted credential form, not this repository or chat. Select the Gmail OAuth2 credential on both Gmail nodes.

Grant only read access if supported by your installed n8n Gmail credential implementation (gmail.readonly). Review the Google consent screen. Do not approve unnecessary write/send/delete permissions. If the installed built-in credential requests broad Gmail scopes that cannot be narrowed, stop and use a read-only OAuth2 credential with Gmail REST HTTP Request nodes instead. The included built-in Gmail nodes are a template and must be tested with the actual n8n version. Do not add email deletion or auto-reply nodes.

The trigger polls new mail every minute, then fetches the full message, normalizes text/headers, calls the authenticated backend and branches on should_create. Keep n8n execution data disabled for private email content, as in the template. Check the installed n8n version's execution retention settings. The backend does not persist raw email body. Gmail trigger starts monitoring after activation; it is not a historic bulk import.

## AI provider

Default AI_PROVIDER=mock is a deterministic fixture, not AI. For real local AI:

1. Install or start Ollama manually and obtain a suitable model (e.g. ollama pull llama3.2:3b), if hardware is adequate.
2. Set AI_PROVIDER=ollama, AI_MODEL to the installed model name, and AI_BASE_URL=http://host.docker.internal:11434 for Docker. If Ollama is unreachable from the backend, configure its listening address carefully; do not expose it publicly.
3. Alternative: AI_PROVIDER=openai-compatible, AI_BASE_URL ending in /v1, AI_MODEL, and AI_API_KEY in private .env. Only use a trusted endpoint because email content is sent to it; use synthetic emails initially.
4. Recreate only the project backend with docker compose up -d --build. Keep TRELLO_MODE=mock initially.
5. Test model output and run the evaluation before enabling Trello live mode.

The AI has no tool access. Output is schema-validated; no action on informational/spam emails is instructed, but LLM prompt injection and misclassification remain possible. Review results with a test inbox. Dates must be explicit ISO YYYY-MM-DD in message text; ambiguous/relative deadlines become null rather than fabricated.

## Trello setup (authorized private test board)

1. Create a test Trello board and list (e.g. AI Inbox). Obtain a Trello API key/token using Trello's official developer interface. Keep them private.
2. Find the actual board and list IDs using the Trello API or board data. Configure TRELLO_API_KEY, TRELLO_TOKEN, TRELLO_BOARD_ID, TRELLO_LIST_ID in .env.
3. Optionally create High, Medium, Low labels on the board and enter their respective IDs in TRELLO_LABEL_HIGH, TRELLO_LABEL_MEDIUM, TRELLO_LABEL_LOW.
4. Set TRELLO_MODE=live only with a real AI provider configured. Restart the project backend.
5. Run the n8n manual trigger on the authorized board. Use new synthetic message IDs (e.g. intern-live-001) if mock mode already processed the original IDs, because idempotency is intentional. The backend posts cards with a hashed email reference, priority, and optional due date. If source data is Gmail, no raw email body is attached. Confirm 3 cards and a skipped newsletter; verify duplicate safety by replaying.
6. Never make a board public unless it contains only synthetic data and you explicitly approve publication.

## API

All data endpoints require X-API-Key. /api/health is public and returns minimal service health.

| Method | Path | Purpose |
|---|---|---|
| POST | /api/workflow/classify | Reserve unique source/message ID, classify and record |
| POST | /api/workflow/sheet-complete | Confirm a successfully upserted Google Sheets task |
| POST | /api/workflow/complete | Optional Trello adapter |
| POST | /api/test | Process synthetic input in mock Trello mode |
| GET | /api/emails | History, filters, offset and limit |
| GET | /api/emails/{id} | Details |
| GET | /api/stats | Actual persisted counts |
| GET | /api/tasks | Task history |
| GET | /api/errors | Sanitized error records |
| GET | /api/settings | Configured provider/mode, not a live external connection test |

An email is uniquely identified by source and message ID. SQL conditions prevent concurrent card creation. The Trello marker is checked against board cards before POST, reducing risk during a retry; an uncertain external create is not automatically retried. Re-run complete for a task_error after reviewing the board. If the process crashes while processing or creating_task, do not blindly reset state; reconcile the database and Trello board first. The database and n8n are not a distributed transaction.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.evaluate_mock
.\.venv\Scripts\python.exe -m scripts.evaluate_live
node --check app/static/app.js
```

The live evaluation requires configured real AI and makes model calls only, no Trello cards. The fixture set is deliberately small; mock fixture accuracy is not a measure of real model quality. GitHub Actions runs tests using Python 3.11 on pushes and pull requests. See docs/TESTING.md.

## Architecture

```mermaid
flowchart LR
  G[Gmail inbox] --> N[n8n trigger + message fetch]
  N --> F[FastAPI classify and deduplicate]
  M[Configurable LLM] <--> F
  F --> D[(SQLite)]
  F --> I{Action required?}
  I -->|Yes| C[Upsert Google Sheets task]
  I -->|No| S[Skip and log]
  C --> D
  S --> D
  D --> W[Authenticated dashboard]
```

## Deployment and submission

The application is local by default; no public endpoint has been published. Choose a hosting provider that supports a persistent volume or managed database and Docker/Python HTTPS apps. Deploy the FastAPI app with HTTPS, a strong secret and persistent database. Use the hosted URL for both n8n HTTP nodes. Keep the private n8n instance local or deploy it separately with persistent credentials and public OAuth callback only as required. Do not expose it by port-forwarding without proper security. Hosting free tiers change; verify quotas and storage before choosing one.

Do not commit .env, database files, credentials, live email data, execution logs or private screenshots. Push the verified project to a user-approved GitHub repository. For the internship, use a synthetic test inbox, sample board with 3+ auto-created cards, dashboard screenshots, test results, GitHub and live demo URLs (or permitted shareable preview). Prepare a private submission report with genuine evidence and verified contribution; do not publish private screenshots or account details.


### Strict read-only alternative (recommended if built-in Gmail scope is broad)

Import n8n/email-triage-readonly.json instead of the native Gmail trigger workflow. The schedule polls a rolling one-day inbox window; persistent message IDs prevent repeated task creation. It includes Gmail list pagination and fetches each full message. This template must be verified in the installed n8n version before activation; the first poll processes messages already in the recent window. Start with a dedicated test inbox.

In n8n create a generic OAuth2 API credential with authorization code grant, Authorization URL https://accounts.google.com/o/oauth2/v2/auth, Access Token URL https://oauth2.googleapis.com/token, scope https://www.googleapis.com/auth/gmail.readonly, and client ID/secret from Google Cloud Console. Request offline access (auth query parameters access_type=offline&prompt=consent) so polling can refresh the token. Copy n8n's displayed redirect URL exactly to the Google OAuth client. Assign this credential to List recent messages and Get full message. The two backend HTTP nodes still use Header Auth, not Google OAuth. Verify the Google consent only requests read-only Gmail access. Do not activate both workflows simultaneously.

## Grok + Google Sheets (user-selected alternative)

This variant replaces Trello as the task destination. Existing historic mock cards remain in SQLite; new actionable messages are written to a private Google Sheet via n8n. The original Trello workflow remains available but inactive. The internship option explicitly names Trello, so confirm that the Sheets variant is acceptable as a comparable original project before final submission.

1. Create a private Google spreadsheet (Inbox Pilot Tasks), rename the first tab to Tasks, and paste the 8 headers from docs/google-sheets-headers.csv into A1 as separate columns. Do not add duplicate headers or blank header columns.
2. In a Docker-enabled PowerShell terminal run scripts/configure-grok-sheets.ps1. Enter your own xAI key locally (hidden), exact Grok text model ID, and optionally private sheet URL. The script preserves the backend API key, rebuilds only Inbox Pilot, and blocks real Gmail data from cloud AI until explicit approval.
3. Import n8n/email-triage-grok-sheets.json as a separate workflow. Leave it inactive. Do not activate the previous workflow while testing this variant.
4. Reuse your existing Header Auth credential in Deduplicate and classify and Confirm Sheets delivery.
5. In Upsert Google Sheets task, select a Google Sheets OAuth credential with write access to the intended sheet. Gmail credentials alone may not include Sheets scope. Select your exact private document and Tasks tab, choose Append or Update Row, Map Automatically, and match on task_key. Set RAW/Let n8n format if available. The key is derived from source and email ID, so synthetic replay uses the same row. Avoid running executions concurrently.
6. Run Manual Test. Expected: 3 Sheets tasks, 1 newsletter skipped, if Grok matches the fixtures. Inspect the actual sheet and dashboard. No Trello requests are made.
7. For Gmail, make a dedicated label named InboxPilotTest and apply it ONLY to synthetic test emails. Use your existing generic OAuth2 credential with Gmail read-only scope on List recent messages and Get full message. The poll query is already restricted to this label. Check OAuth permissions; do not broaden Gmail scope.
8. Real Gmail data sent to Grok is an external cloud disclosure and may consume xAI credits. Test synthetic workflow first. Only after explicit approval of the selected test inbox/label and destination, set ALLOW_GMAIL_CLOUD_AI=true in .env and recreate the backend. Do not process sensitive mail or activate without user approval.
9. Use new synthetic IDs for new model evaluations; existing message IDs intentionally deduplicate. If sheet upsert fails, the backend remains classified and replay can retry. An append-or-update operation is not a distributed transaction; inspect the sheet before retrying a failed execution.

The Grok API uses xAI's Responses endpoint with response storage disabled on the request and Pydantic schema validation. This does not establish provider-side zero retention; consider the provider's privacy terms. Credentials are never exported in workflow JSON.

### GroqCloud variant (different service from xAI's Grok)

If your key starts with gsk_, use scripts/configure-groq-sheets.ps1 instead of the xAI script. It validates the key against Groq's official models endpoint, lists available model IDs, selects a supported candidate when available, and configures the existing OpenAI-compatible chat completions adapter with AI_PROVIDER=groq and AI_BASE_URL=https://api.groq.com/openai/v1. Use n8n/email-triage-groq-sheets.json (or the generated private -local variant). All Google Sheets steps remain the same. Real Gmail cloud processing remains off until explicit approval.

For the primary Groq version, select the tested Gmail credential type on both Gmail nodes in your actual n8n version. Use the test label and exact subject (GMAIL_TEST_SUBJECT) only. For a single test message, disable pagination if the installed n8n version rejects its configuration. The exported file contains placeholders, not account credentials.
