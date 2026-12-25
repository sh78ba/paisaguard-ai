# Day 1 — 25 December 2026

Implemented the platform foundation, migration, authenticated ledger, synthetic demo, Python calculations, dashboard, transaction management and Sarvam summary tool. See [README.md](README.md) for setup.

- PostgreSQL 15 on an isolated local socket passed Alembic upgrade, downgrade, re-upgrade and schema check. Docker Compose configuration validated. The PostgreSQL 16 container was not started.
- Seven pytest cases passed with one Starlette TestClient deprecation warning. Ruff lint and format checks passed.
- ESLint, Prettier and Next production build passed. Local FastAPI and production Next servers started. Chromium checked demo figures, month selection and transaction create, update and delete through PostgreSQL. No page overflow at widths 320, 390 and 1440 pixels. Health and readiness passed.
- Live sarvam-105b tool calling verified through the dashboard with HTTP 200 and ₹12,500.00 for November. FastAPI now reads the project root .env as well as backend/.env. No Git repository existed at inspection. No commits or publication. Master prompt absent from this workspace. Day 2 scope awaits the owner's prompt.

## Day 1 interface revision

The new layout passed frontend lint, Prettier and the production build. Chromium verified demo access, the balance toggle, month switching, creating, editing and deleting a transaction, and sign-out. Checked page width at nine sizes from 320 to 1440 pixels. No new Sarvam requests were made during this redesign.

### Graphite interface

Kept the graphite and mint design with the original silver rupee graphic. Added transaction search, responsive dialogs, status messages, network recovery and reduced-motion support. Chromium and WebKit passed the local production build checks with motion enabled and reduced. The checks covered nine widths from 320 to 1440 px, transaction changes, dashboard retry and sign-out. Chat responses and failures were simulated for the UI checks.

## Sarvam integration

- Reviewed [docs index](https://docs.sarvam.ai/llms.txt), [AI developer instructions](https://docs.sarvam.ai/api/developer-tools/build-with-ai.md) and [chat completions](https://docs.sarvam.ai/api/token-factory/chat-completions).
- backend/assistant.py uses sarvamai 0.1.52, SarvamAI.chat.completions_v2 with sarvam-105b, a required financial_summary function and a server-only key. The system prompt and question go to Sarvam. The ledger stays local. The backend validates requested field names, runs the tool against authenticated monthly figures and renders its result directly. No generated prose or amounts are accepted.
- backend/main.py exposes POST /api/chat. frontend/app/page.tsx supplies the selected month and question. Each question is independent. Requests have a configured timeout, no SDK retries and a 429 response with Retry-After guidance.
- backend/test_day1.py exercises SDK serialization and parsing via httpx.MockTransport, malformed fields, rate limiting and timeout. The local proxy returned 503 without a key.

## Live verification on 25 December 2026

- In Chromium, the local Next.js demo loaded the November 2026 PostgreSQL ledger. Selecting “How much did I save?” sent an authenticated POST /api/chat. The backend used the live sarvam-105b SDK client and accepted the financial_summary tool selection. HTTP 200 returned the following Python-rendered result, also verified in the browser.

```text
Your finances for 2026-11
Savings: ₹12,500.00
```

The result matches ₹45,000 income less ₹32,500 expenses.
