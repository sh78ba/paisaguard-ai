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

# Day 2 — 26 December 2026

The Day 1 baseline passed seven tests, frontend lint and a production build before changes. Added Documents, reviewed transaction imports, merchant corrections and Money leaks. See [local verification](README.md#documents-and-money-leaks).

## Sarvam integration and evidence

Reviewed the [SDK guidance](https://docs.sarvam.ai/api/developer-tools/build-with-ai.md), [Extract overview](https://docs.sarvam.ai/doc-ai/extract/overview), [configuration](https://docs.sarvam.ai/doc-ai/extract/configuration), [supported formats](https://docs.sarvam.ai/doc-ai/api/document-intelligence/languages-formats-limits) and [result contract](https://docs.sarvam.ai/doc-ai/extract/response-format).

- The server uses sarvamai 0.1.52 and AsyncSarvamAI.doc_ai.extract with sarvam-vision-v1, basic mode, a transaction schema, JSON output and a per-attempt idempotency key. It polls get_status and reads get_results only for completed jobs. Transient errors get up to three attempts per operation. Partial results cannot enter review.
- Merchant corrections take precedence over deterministic rules. Up to 30 distinct unfamiliar descriptions per file go to the sarvam-105b categorise tool. Only allowlisted category labels are used. Unresolved entries default to Other for review.
- Live SDK verification with a synthetic one-page bank statement matched all 19 rows on date, merchant, amount, direction, reference and currency. The unfamiliar merchant received a 105B suggestion. The database still held 75 ledger entries at Needs Review.
- The first browser attempt timed out waiting for review. A fresh Chromium run against local production Next.js, FastAPI and PostgreSQL downloaded and uploaded the PDF (HTTP 202), reached Needs Review, compared all 19 rows against the generator and verified them individually. Confirmation returned HTTP 200 and the ledger contained 94 entries. Eight cards appeared. Evidence, Accept and Dismiss worked. No horizontal page overflow was detected at 320, 390, 768, 1024 or 1440 pixels on overview, upload, review, opportunities and the evidence drawer.
- Only the synthetic bank PDF was verified against the live extraction API. JPEG, PNG and TIFF validation were exercised locally. Other document layouts remain unverified live. The worker is in-process and requires re-upload after interruption.

## Verification

PostgreSQL upgraded to d2_documents and Alembic detected no pending changes. All 18 tests passed, including the original seven, with one Starlette TestClient deprecation warning. The JPEG test caught a missing frame count attribute, now handled as a single frame. Ruff lint and format checks, ESLint, Prettier and the production build passed. No submission, publication or Git commit. Day 3 awaits a separate prompt.
