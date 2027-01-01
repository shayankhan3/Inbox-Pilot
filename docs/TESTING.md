# Verification and testing status

## Executed during initial build

- Deterministic mock evaluation: 20/20 synthetic examples matched expected category, action and explicit ISO deadline fields (docs/mock-evaluation.json).
- Python source compilation: passed.
- JavaScript syntax check: passed.
- Workflow JSON parsed and structurally checked: see verification output.
- Docker engine was unreachable from the available shell; no containers changed.
- Dependency install could not resolve FastAPI, so the actual FastAPI/SQLAlchemy server and pytest integration suite were not runnable in this environment.

## Pending on the user's PC

- Start Docker Desktop and launch this project with scripts/setup.ps1 -Start.
- Confirm HTTP health and login using the generated local API key.
- Run full pytest suite and record actual output.
- Import workflow into existing n8n and check node versions/credentials.
- Test 4 synthetic workflow messages: 3 mock cards + 1 skipped newsletter, then replay.
- Configure and evaluate real AI model on 20 synthetic examples.
- Verify read-only Gmail access and test incoming synthetic email.
- Configure an authorized Trello test board, labels and credentials; run real flow and verify 3+ cards, with duplicate replay.
- Capture genuine screenshots of workflow, dashboard, tests and synthetic Trello board.
- Deploy an HTTPS demo or provide a shareable preview allowed by internship instructions.

## Limitations

The deterministic rules are only fixtures; live classification accuracy is unknown. Explicit ISO due dates are supported; ambiguous relative dates are left null. Integration configuration indicators do not claim a live provider connection. External Trello card creation and SQLite logging cannot form one distributed transaction; the reconciliation marker reduces duplicate risk, but manual reconciliation is needed after interrupted operations. Do not classify confidential emails using a third-party AI provider without authorization.
# Latest verification - 2027-01-01

Runtime confirmed with real Groq API and actual Gmail-to-Sheets delivery. See live-ai-evaluation.json and live-ai-retry-evaluation.json for measured initial/retry outcomes. Failed responses were not silently treated as correct. An injection test incorrectly produced an actionable Spam response before the additional safety guard; no evaluation task was sent to Google Sheets. Source hardening is complete and offline checks passed; Docker rebuild and live retest are required to verify the new code. The final report distinguishes these results.

## Post-rebuild regression

User rebuilt Docker and HTTP health/settings confirmed Groq + Sheets. The injection fixture passed (Spam, no action, null deadline). The invalid-date fixture failed model validation on both attempts, so no task was produced. All four API/isolation checks passed; sheet task count unchanged. Deterministic mock evaluation re-run 20/20; full pytest remains pending due to missing dependencies in agent shell. See reliability-retest.json.

## GitHub Actions verification

The private repository CI run succeeded: 32 pytest cases passed (1 warning), mock classification 20/20, and JavaScript syntax check passed. See github-ci-evidence.json for the verified run and commit. CI tests use mocks/fixtures; real Groq and Sheets integration results are separately recorded above.
