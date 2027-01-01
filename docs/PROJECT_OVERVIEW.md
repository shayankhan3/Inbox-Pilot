# Inbox Pilot - AI Email Triage & Google Sheets Task Automation

**Selected final project variant:** Gmail -> n8n -> GroqCloud -> Google Sheets -> FastAPI/SQLite dashboard. The original Trello adapter remains optional; Google Sheets is the primary destination by the intern's choice.

- Start the project with Docker Compose using the local setup script. Existing n8n is reused and never recreated by this compose project.
- Configure real Groq (not xAI Grok) via scripts/configure-groq-sheets.ps1.
- Import n8n/email-triage-groq-sheets.json, use the existing Header Auth credential for backend HTTP nodes, Gmail read-only credential for Gmail API nodes and Google Sheets OAuth for the upsert node. In the actual installed n8n version, the Gmail credential was selected via Predefined Credential Type and pagination was disabled for the one-message test. Use only the test label InboxPilotTest and approved subject during validation.
- Configure a private Tasks worksheet with the eight headers from docs/google-sheets-headers.tsv. Match on task_key.
- See docs/TESTING.md and real model evaluation files for the measured results and remaining submission requirements.

No API key, private worksheet ID, Gmail data or credential export should be committed. The private spreadsheet-specific workflow is excluded via .gitignore.
