# Inbox Pilot — Shareable demonstration

**Exported, read-only evidence of the tested automation.** This page is not a live hosted backend. For privacy, it contains only synthetic records and aggregate test results from the verified local deployment on 1 January 2027.

## Live integration: test workflow

Gmail (dedicated test label) → n8n → FastAPI + GroqCloud → Google Sheets → SQLite dashboard.

The local automation processed four synthetic workflow inputs: three actual Google Sheets deliveries and one skipped newsletter. A separate controlled Gmail test produced a fourth Sheets task. The duplicate replay did not create new rows.

### Actual synthetic tasks exported from the running backend

| Category | Task title | Task description | Priority | Deadline | Delivery |
| --- | --- | --- | --- | --- | --- |
| Urgent | Approve invoice | Approve the invoice immediately | High | — | Sheet task created |
| Meetings | Confirm meeting | Respond to confirm the meeting. | Medium | — | Sheet task created |
| Work | Submit project report | Submit the project report by the specified deadline. | High | 2027-01-15 | Sheet task created |

These are the actual classification fields from the three synthetic delivery records, not invented demonstration results. Private email IDs, sheet URLs, credentials, and real Gmail contents have been excluded.

## Verification

| Check | Observed result |
|---|---|
| Real Groq model | openai/gpt-oss-20b |
| First-pass exact match (20 synthetic fixtures) | 14/20 |
| Combined exact match after retry | 17/20 |
| Mock fixture evaluation | 20/20 |
| Pytest CI | 32 passed, 1 warning |
| Prompt injection regression | Blocked |
| Invalid-calendar-date regression | Model validation failed safely; no task delivered |

- [Real-model evaluation](live-ai-evaluation.json)
- [Failed-case retry evaluation](live-ai-retry-evaluation.json)
- [Post-rebuild regression](reliability-retest.json)
- [GitHub Actions verification](https://github.com/shayankhan3/Inbox-Pilot/actions/runs/53136771275)
- [Importable n8n workflow template](../n8n/email-triage-groq-sheets.json)
- [Setup and source code](../README.md)

The running application intentionally remains local and authenticated. The exported demonstration contains no personal mailbox data. Google Sheets was selected instead of Trello as the comparable task destination; the internship guide permits original projects demonstrating comparable skills.
