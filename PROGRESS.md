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

# Day 3 — 27 December 2026

The baseline passed all 18 tests, ESLint and the production build. The Day 3 changes add a bounded read-only assistant, saved monthly conversation snapshots, speech transcription and the purchase simulator. Local steps and assumptions are in [README.md](README.md#voice-assistant-and-purchase-comparisons).

## Product verification

| Product | Official operation | Implementation | Feature and live status |
| --- | --- | --- | --- |
| Saaras v4 | [speech_to_text.transcribe](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe), saaras:v4 | backend/speech.py, frontend/lib/voice.ts, frontend/app/assistant.tsx | Live English auto-detection passed via synthetic Chromium microphone input and separate WAV upload. Hindi, Hinglish and Assamese request mappings tested locally only. |
| Sarvam 105B | [chat.completions_v2](https://docs.sarvam.ai/api/token-factory/chat-completions), sarvam-105b | backend/agent.py, backend/main.py, backend/purchase.py | Live purchase intent, explanation selection, streamed comparison and savings question passed. |
| Document AI | [doc_ai.extract, get_status, get_results](https://docs.sarvam.ai/doc-ai/extract/overview), sarvam-vision-v1 | backend/extraction.py, backend/documents.py | Live synthetic PDF recheck matched 19 of 19 entries on six fields. Needs Review left all 75 original transactions intact. |

The agent can invoke get_financial_summary, get_transactions, get_spending_by_category, compare_monthly_spending, get_recurring_payments, detect_money_leaks, calculate_cash_flow, simulate_purchase and calculate_emi. It can run up to five distinct financial tools before final explanation selection. Pydantic rejects unknown fields. Only server-rendered facts and cards are shown. The user's session supplies ownership. No model chain of thought is displayed or saved.

## Verification

- PostgreSQL upgraded to d3_conversations and Alembic found no pending schema changes. All 34 tests passed, with one existing Starlette TestClient deprecation warning. Ruff, ESLint, Prettier and the Next production build passed.
- Chromium used a synthesized question through a simulated microphone. The final production build run transcribed “Can I afford a 25000 rupee phone next month?” and sent it without edits. The November demo returned ₹12,500 cash left against a ₹29,000 buffer. The earliest projected cash date was 1 March 2027. Default financing gave ₹2,221.22 regular instalments and ₹1,654.65 interest. The standalone zero-rate case showed ₹2,083.33 regular instalments.
- Earlier testing exposed a duplicate simulation. Already executed tools are now removed from the choices and duplicate execution is blocked. A later local proxy connection reset interrupted one transcription. Added an explicit clip retry and ran the final check with a 65-second API keep-alive. Recording, upload, saved history with a single comparison and the savings question passed. No horizontal page overflow on assistant results or simulator at 320, 390, 768, 1024 and 1440 px. Physical microphones and non-English recordings remain untested live.
- No full digital twin or advanced savings goals. Day 4 awaits a separate prompt.

# Day 4 — 28 December 2026

The Day 3 baseline passed 34 tests, frontend lint and production build. The financial twin, goal manager and savings actions now share the authenticated ledger. [Architecture, assumptions and demo](README.md#financial-twin-and-savings-planner) are in README.

## Agent and integration verification

Reviewed the [developer guidance](https://docs.sarvam.ai/api/developer-tools/build-with-ai.md) and [V2 chat contract](https://docs.sarvam.ai/api/token-factory/chat-completions). The existing server-side sarvam-105b integration in backend/agent.py now exposes 13 financial tools with the original five-execution limit. New tools call deterministic Python in backend/twin.py.

- Live simulate_financial_scenario returned ₹12,000 lower savings over six months of ₹2,000 higher rent. The unemployment case first reached negative closing cash in January 2027. An early rent test failed validation and another also requested a purchase. Planner results now restrict the next choice to explanation. The rerun produced a single relevant result for each planning question.
- Live calculate_goal_completion returned ₹16,666.67 required per month and a ₹4,166.67 monthly gap for ₹1 lakh in six months on a fresh demo. Live generate_savings_plan returned a potential ₹500 from one average delivery order before replacement costs. Live get_savings_goals correctly reported the new demo had no goals. A purchase question without a price requested clarification.
- Chromium checked all seven pages at widths 320, 390, 768, 1024 and 1440 with no horizontal page overflow observed. Verified rent and unemployment results, goal creation and editing, action acceptance, completion, explicit confirmation, dismissal and projected timelines. The assistant rendered a live job-loss comparison. A synthetic PDF reached review with 19 rows through Document AI. An uploaded synthetic English WAV went through Saaras v4 and returned a phone purchase comparison using 105B. No physical microphone test today.

## Checks

Local PostgreSQL upgraded to d4_planning and Alembic reported no pending changes. The full suite passed 54 tests with the existing Starlette TestClient deprecation warning. Ruff lint and formatting, ESLint, Prettier and the Next production build passed. Forecasts are illustrative, confirmed amounts are self-reported and no scenario changes actual ledger balances. No commit, push, publication or submission. Day 5 awaits a separate prompt.

# Day 5 — 29 December 2026

Read the persistent instructions and prior logs. HACKATHON.md was absent at inspection and is restored for the final brief. Audited the authenticated ledger, extraction and review, agent tool allowlist, audio path, EMI, scenario calculations, goals and action confirmations. The baseline passed 54 tests plus frontend lint, TypeScript and build.

- Added explicit per-file permission before Sarvam processing, owner-only deletion of finished extraction records, origin checks, bounded uploads including chunked requests, per-process write throttling, credential warnings, sanitised validation errors, hidden SQL parameters, secure-mode API docs restrictions and migration-aware readiness. Clients in the automated tests use distinct addresses to isolate rate counters.
- Final suite passed 57 tests with the existing Starlette TestClient deprecation warning. Ruff lint and formatting, ESLint, tsc --noEmit and the Next production build passed. Local PostgreSQL migration and model checks passed. No new revision was needed.
- Both production Docker images built locally. An isolated offline API image migrated temporary SQLite and imported FastAPI. Alembic warned that unnamed checks are omitted on SQLite table recreation. Production uses PostgreSQL. The standalone web entrypoint passed Node syntax checking. Render and Vercel deployments were not run.
- Live /api/chat returned ₹12,500 November savings. Two Chromium runs used fresh synthetic demos, Document AI, Hindi audio through Saaras v4 and 105B purchase tool selection. Each verified the 19 source rows before import and retained all 94 ledger entries after local document deletion. December cash after the test purchase was ₹25,597. No horizontal overflow was reported at five widths from 320 to 1440. See [evidence](HACKATHON.md) and [screenshots](docs/screenshots).
- Verified environment files are ignored. A local targeted scan checked the working files, current branch history and browser assets for configured secrets and common token patterns. No matches remained after excluding a blank template assignment incorrectly matched across a newline. This was not a third-party security assessment.
- Prepared the deployment runbook, demo script and submission draft. No open-source license was approved. No deployment, submission, public post, Git commit or push was made by the assistant. The owner must review, publish and supply the actual links.

## After Day 5 — dashboard, voice and reconciliation

Implemented the five prioritised changes documented in README. No schema change. Live 105B ranking and Bulbul playback details are in HACKATHON.md. All 65 backend tests passed with one Starlette TestClient deprecation warning. Ruff lint and formatting, ESLint, Prettier, TypeScript and Next production build passed. Chromium verified dashboard widths of 320, 390, 768 and 1440 pixels, the automatic six-month rent comparison and English audio loading. API tests cover match review, rollback, user isolation, linking, separate entries and repeat confirmation using synthetic fixtures. No deployment or publication.
