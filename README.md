# PaisaGuard AI

PaisaGuard AI helps you track spending and savings in Indian rupees. Explore a synthetic Indian household ledger, manage transactions and ask about the selected month's figures.

**Sarvam Year-End Hackathon · Resolution 03 — Save More Money** · [Evidence](HACKATHON.md) · [Demo script](docs/demo-script.md) · [Submission draft](SUBMISSION.md)

A bank balance alone cannot answer whether a phone is affordable after rent, debt payments and savings commitments. PaisaGuard turns reviewed transactions into an evidence-based spending review and a comparison of future cash flows. It supports editable voice questions, purchase comparisons, a financial twin and priority savings goals.

![Synthetic financial overview](docs/screenshots/overview.png)

Captured in a local Chromium demo — [Review](docs/screenshots/review.png) · [Money leaks](docs/screenshots/leaks.png) · [Voice result](docs/screenshots/voice.png) · [Financial twin](docs/screenshots/twin.png)

## Architecture

```mermaid
flowchart LR
  UI[Next.js and Recharts] -->|Same origin /api| API[FastAPI and Pydantic]
  API -->|Owner-scoped SQLAlchemy| DB[(PostgreSQL)]
  API -->|Consented uploads| Extract[Sarvam Document AI]
  API -->|Short audio| STT[Saaras v4]
  API -->|Requested spoken reply| TTS[Bulbul v4 Flash]
  API --> Agent[Bounded tool runner]
  Agent <-->|Tool selection and verified facts| LLM[Sarvam 105B]
  Agent --> Calc[Python financial calculations]
  API --> Calc
```

The frontend uses TypeScript, Tailwind CSS and shadcn/ui components. Alembic manages database changes. The backend uses the official Sarvam SDK for [105B chat and tool calls](https://docs.sarvam.ai/api/token-factory/chat-completions), [Document AI Extract](https://docs.sarvam.ai/doc-ai/extract/overview) and [Saaras transcription](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe). Docker builds are available for both services.

## Dashboard, forecasts and reconciliation

- Open **Explore demo** and expand **How it’s scored**. November scores 71 out of 100. Saving earns up to 40 points at a 20% savings rate. The cash buffer earns up to 35 at three months of rent, food, transport and EMI after deducting non-emergency goal allocations. Loan payments earn 25 at zero EMI and decline linearly to zero at half of income. Python rounds each component down and caps it within its range. Missing income or essential spending leaves the score blank. These illustrative thresholds are independent of credit reporting.
- When multiple ideas exist, the visible dashboard requests `POST /api/prioritize?month=2026-11`. Sarvam 105B receives broad topics and selects an index. Python supplies the amounts and the default order if ranking fails. This can use API credits.
- In **Financial twin**, move the rent slider to ₹3,000. After 350 ms the six-month demo forecast updates to ₹94,500. Compare moves focus to the chart. Estimates depend on the assumptions.
- In **AI assistant**, ask a question and choose **Listen** on a saved reply. `POST /api/playback?key=<turn id>&language=English` sends the answer to [Bulbul](https://docs.sarvam.ai/api-reference/text-to-speech/convert). Selecting Hindi sends a shorter Hindi summary of the tool results. The service receives financial figures. Generated WAV files are held in browser memory. Assamese remains available for speech input only.
- Review a bank statement, then a card statement with an overlapping payment. When confirming, the server checks the existing ledger for the same amount and transaction type within three days. It considers matching references, card destinations, transfer accounts or merchant and date/account overlap. Choose **Link** to reuse the existing entry or **Keep as a separate entry** for distinct payments. Reconfirm to finish. No rows are written while a match is unresolved. This checks against prior entries and does not reconcile statement totals or detect repeated rows within a single new file. Link decisions live in document drafts. No new migration is required.

## Local setup

Use Python 3.11, Node 22+ with npm and Docker Compose v2. From the repository root, generate a local password for a new database. The command preserves an existing backend/.env. If switching from an existing setup, use a fresh copy of the template and fill both password positions with the same URL-safe value.

```sh
if [ ! -f backend/.env ]; then
  password=$(openssl rand -hex 24)
  sed -e "s/^POSTGRES_PASSWORD=$/POSTGRES_PASSWORD=$password/" -e "s/REPLACE/$password/" backend/.env.example > backend/.env
  unset password
fi
docker compose --env-file backend/.env up -d --wait db
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --host 127.0.0.1 --port 18123 --timeout-keep-alive 65
```

Alternatively point DATABASE_URL in backend/.env to an empty local PostgreSQL database using the postgresql+psycopg driver and skip Docker. For chat, voice and document extraction, set SARVAM_API_KEY in the project root .env and restart FastAPI. The dashboard uses sarvam-105b. FastAPI also accepts a nonempty backend/.env override. Process environment variables take precedence. Keep keys out of the frontend. SARVAM_TIMEOUT defaults to 20 seconds. Enable SECURE_COOKIE for HTTPS.

In another terminal from the root run

```sh
cd frontend
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000). Next proxies /api to the backend. To change the backend origin copy frontend/.env.example to frontend/.env.local and adjust API_ORIGIN before building. The [API explorer](http://127.0.0.1:18123/docs) lists the contracts. GET /api/health checks the process and GET /api/ready checks the transactions table.

## Verify locally

1. Click **Explore demo** for a new isolated ledger of 75 transactions from September through November 2026. Each month has ₹45,000 income, ₹32,500 net expenses and ₹12,500 savings (27.78%). The November closing balance is ₹37,500.
2. Switch months and check the balance. Add an expense, open its row under Transactions, edit and delete it. The figures should return to their original values.
3. Open AI assistant and ask “How much did I save?” With a valid key, expect ₹12,500.00 on an unchanged demo. Without a key the agent emits an SSE error with status 503 and setup guidance. Only send synthetic questions.
4. Sign out and create an account with an email and at least ten password characters. The new ledger should be empty.

## Financial twin and savings planner

Existing installations need `alembic upgrade head` from the activated backend environment before restarting. Revision `d4_planning` adds goals and savings actions. No new packages or API keys are needed. The twin works locally without AI.

1. Choose **Explore demo → Financial twin** (Twin on small screens). Start in November 2026. Compare a ₹2,000 rent increase over six months. The baseline closes at ₹1,12,500 and the scenario at ₹1,00,500. Select a chart month or use its keyboard-accessible month button to inspect both sets of figures.
2. Try three months of unemployment over a three-month projection. The closing balance reaches −₹60,000. Use **Reset** to clear the scenario. Enable monthly income editing to model irregular income in both paths.
3. Under **Goals**, save a Phone target of ₹25,000 with ₹5,000 allocated, ₹10,000 monthly and a 31 January 2027 deadline. Baseline completion is January 2027 on a fresh demo. Run a new forecast to see how the scenario shifts the timeline.
4. Under **Action plan**, accept and complete an idea. Confirmed savings stay at zero until you record an amount. Enter only savings you actually observed. Reconfirming replaces the previous figure. To reopen a confirmed action, first reset its amount to zero.
5. Ask the assistant “How can I save ₹1 lakh in six months?” or “What happens if I lose my job for three months?” Use a fresh demo to compare with the examples above. Include a price when asking about purchases.

### Architecture and formulas

The Next.js twin screen calls authenticated FastAPI routes. `POST /api/twin?month=YYYY-MM` returns both paths from the same ledger snapshot. `GET /api/planner?month=YYYY-MM` returns goals and the action plan. Goal writes use `/api/goals` and `/api/goals/{id}`. Decisions use `PUT /api/actions/{key}`. PostgreSQL stores goals by owner and action records by owner and evidence key. Forecasts are read-only. Saved conversation cards retain their original snapshot.

- `backend/twin.py` uses integer paise, Decimal ratios and calendar month-ends. Baseline starts with the selected closing balance and repeats reported income and net expenses, including any unusual entries. Optional income overrides replace individual months in both paths. The engine compares one change at a time over 1, 3, 6 or 12 months.
- Salary changes adjust total income with a zero floor. Unemployment removes all income for the specified months. A rent increase, food reduction or subscription cancellation repeats each month. Reductions cannot exceed the category total. A purchase or shock occurs in month one. A new EMI adds the specified payment only during its term. Existing EMI repeats throughout. No interest on reserves, inflation, income growth or debt expiry is inferred.
- Monthly net equals income less expenses. Closing cash equals previous cash plus net. Deficit equals the positive part of negative net. Cumulative savings equal closing cash less opening cash. Scenario differences use modified less baseline. Negative balances remain visible.
- Goals are earmarks within cash and apply across month selections. Available cash equals closing cash less goal allocations and other reserved funds. Monthly contributions use positive net after covering negative cash. Lower priority numbers go first, then earlier deadlines and creation order. Contributions stop at the target. A modified total monthly target caps contributions and reserves any unused funded portion. It never increases net savings. If balances fall short, other reserves are released first, then emergency allocations and lower priority goals.
- Coverage equals nonnegative spendable cash plus available emergency allocations divided by monthly rent, food, transport and EMI. No ratio is shown if these expenses are zero. Goal progress equals allocated divided by target. Required monthly savings round remaining paise up over remaining month-ends through the deadline. A missing date means funding cannot be projected within 360 months. After the visible window, income reverts to the selected month before continuing persistent changes. A hypothetical new goal receives surplus after existing goals.
- Purchase comparisons protect non-emergency earmarks and the greater of the emergency allocation or selected emergency buffer. Planned contributions set a floor for the purchase savings target. The planner never transfers funds, repays a loan or writes a ledger transaction.
- Action estimates reuse the Money leaks engine. Pending and accepted actions contribute to potential savings. Completed and dismissed actions do not. Confirmed amounts are self-reported and never credited to the ledger or projected automatically. The emergency allocation suggestion has zero new savings value.

## Voice assistant and purchase comparisons

On an existing installation run `alembic upgrade head` in the activated backend environment, then restart both services. The earlier revision `d3_conversations` adds per-user history. The standalone simulator works without a Sarvam key.

1. Open **Explore demo → AI assistant** and select November 2026. Choose **Auto** or a language. On localhost or HTTPS, grant microphone permission and press **Record**. Ask “Can I afford a ₹25,000 phone next month?” and stop. Alternatively use **Upload audio** with a browser-decodable clip up to 12 MiB and 30 seconds.
2. Check the editable transcript, especially the price. Use digits for amounts, annual rates and terms. Select **Send** to run the assistant. Watch the tool status and compare cash, waiting and EMI. Reopen the assistant for saved results. A failed transcription can be retried from browser memory. No automatic resubmission.
3. Open **Should I buy?** to change the date, method, priority, down payment, term, rate, monthly target or reserve. Select **Compare options**. Try 0% to see how the financing cost changes. Neither path writes transactions.

The browser stops recording at 29 seconds and converts audio to mono 16 kHz PCM WAV. The server accepts at most 30 seconds. The speech service receives the audio. PaisaGuard does not store audio in its database. English, Hindi and Assamese use en-IN, hi-IN and as-IN. Hinglish uses hi-IN with codemix. Auto uses unknown. The interface and verified explanations are in English.

The server reads the owner from the session. POST /api/agent streams tool_started, tool_completed, result, delta, saved, error and done events. Each question allows up to five distinct read-only financial tools. Sarvam receives the question, selected month and concise verified facts, with no raw ledger rows attached. It selects tools and orders explanatory facts. Python renders every financial statement and number. The original /api/chat endpoint remains available. GET /api/history?month=2026-11 returns up to 50 recent successful turns for that month. Stored results are snapshots. Each question is evaluated independently.

### Simulator assumptions

The selected ledger close is the starting balance. The earliest purchase is the first day of the next month. Future complete months repeat the selected cash flow less a monthly savings target (default 10% of income). The buffer includes an emergency reserve (default one month of rent, food, transport and existing EMI) plus upcoming subscriptions estimated from the selected month. These are estimates from history, with no actual bill calendar or intramonth salary forecast. The example compares cash at the requested date, the earliest affordable cash date from ledger close and financing at the requested date.

Financing defaults to 12 months at 12% nominal annual interest with zero down. Monthly reducing-balance interest and instalments round to the nearest paise, with the final instalment adjusted to settle the balance. The largest instalment must fit the surplus after the monthly target. Immediate EMI cash excludes future instalments. Fees are excluded. Without recorded income and positive spending, the verdict is insufficient data. These scenarios are illustrative.

## Documents and Money leaks

For an existing installation, update packages with `python -m pip install -r requirements.txt` and run `alembic upgrade head` in the activated backend environment before restarting the API. No separate worker is needed.

1. Choose **Explore demo → Documents → Download demo statement**. The synthetic Aranya Demo Bank PDF contains 19 December 2026 entries. Keep it open for comparison.
2. Select **Bank statement**, drop the PDF or choose it, read and tick the per-file consent box, then click **Upload & extract**. Uploading sends the file to Sarvam. Unknown merchant descriptions may also go to Sarvam 105B for category suggestions. Use synthetic data only for demos.
3. Open **Review 19 rows** when processing finishes. Compare dates, amounts, descriptions, references and directions with the PDF. Correct categories and check the paying and receiving accounts for internal movements. Review the two same-day Zomato entries individually. Only tick **Verified** for rows you can confirm. Edits clear the tick. Leaving review discards unsaved edits.
4. Confirm the selection and import once. Completion is final and unchecked rows are skipped. If you import all 19 synthetic entries, the demo will have 94 transactions. A repeated identical file returns the existing job. Different files may contain overlapping transactions, so compare against the ledger before importing.
5. Open **Money leaks** for December. Inspect **Evidence**, then accept, dismiss or reset an idea. Dismissal excludes it from the overview estimate. Changing the underlying evidence can reset a decision. No action moves money or cancels a service.

The same workflow accepts credit card statements, UPI screenshots, receipts and utility bills. Use one unencrypted PDF, JPEG, PNG or TIFF at a time with the correct file type. App limits are 8 MiB, 20 pages, 24 megapixels across image frames and 500 extracted rows. Confirm only posted INR payments, never an unpaid bill or a due date. No currency conversion is provided.

Jobs run inside FastAPI. Upload streams close after validation and the worker holds input bytes in memory. PostgreSQL retains job metadata, extraction JSON, drafts, corrections and decisions. Failed jobs can be retried by re-uploading the same file. Processing has a 180-second deadline. Interrupted jobs become failed on the next list, detail or upload request after 195 seconds. Restarting does not resume an in-flight job. Provider processing is subject to your Sarvam account and may consume credits.

### How savings estimates work

Python compares the selected month with the previous calendar month. Subscription matches span 23–38 days and split any price increase from the base fee. Cancellation is conditional on your own usage review. Three or more recognised delivery charges suggest replacing one average order before replacement costs. Shopping above 10% of recorded income uses an illustrative cap. A spike requires at least twice the previous positive net category spend and at least ₹500 more.

Matching same-day charges on one account are candidates for review. Extra copies, bank charges, late fees and residual spikes count once in the annual estimate. Recurring scenarios use twelve months. The engine allocates estimates against remaining net category spend after refunds and earlier scenarios. Figures are illustrative and may change with category corrections or incomplete history.

## Interface

Use Transactions to search by merchant, category or type in the selected month. The eye button hides the overview balance while you switch screens. It leaves other figures visible. The app follows your device’s reduced-motion preference. If a chat request fails, your typed question stays in the composer.

## Design and limitations

Account opening balances and positive transaction amounts use integer paise. Refunds reduce expenses in the month received. Enter credit purchases as expenses and the later payment once as a repayment. Transfers and repayments move money between owned accounts and have zero effect on consolidated cash flow. Available balance includes all opening balances and cumulative net flows through the selected month. It includes card liabilities. Savings rate is undefined without income. The selector lists months with entries.

Argon2 passwords and one hashed, revocable 12-hour session per user back an HttpOnly SameSite Strict cookie. Queries filter by owner and PostgreSQL composite foreign keys enforce ownership. Demo ledgers persist after sign-out. Each ledger is loaded into memory. Demo accounts have no automatic cleanup. Use synthetic data only. This is a demonstration, not a bank integration or a service cleared for personal financial documents.

## API and safeguards

Next.js forwards /api requests to the configured backend. API responses use no-store. After sign-in the browser sends the session cookie. Locally, open /docs on the backend for exact request and response schemas. Interactive docs are disabled when SECURE_COOKIE is true.

| Route under /api | Method and purpose |
| --- | --- |
| health, ready | GET process status and migrated database readiness |
| demo, register, login, logout | POST create an isolated demo, create an account, sign in or revoke the session |
| dashboard, transactions | GET optional month=YYYY-MM. POST transactions creates an entry. PUT or DELETE transactions/{id} changes an owned entry |
| documents/demo.pdf, documents | GET the synthetic PDF or list jobs. POST documents?kind=Bank%20statement with multipart file and consent=true returns 202 |
| documents/{id}, documents/{id}/confirm | GET job detail, DELETE local extraction or POST selected verified rows to confirm |
| leaks/{id}, actions/{key} | PUT leak decisions or plan status and explicit confirmed amounts |
| speech, agent, history, chat | POST speech?language=Hindi with multipart WAV, POST agent with question and month for SSE, GET history by month, POST chat for a single summary |
| purchase, twin, planner, goals | POST purchase with month in JSON. POST twin and GET planner with month in query. POST goals or PUT goals/{id} with month in query. DELETE goals/{id} |

Use a unique app password. Never send bank passwords, OTPs, UPI PINs or CVVs through documents, audio or chat. There is no bank login. The app blocks common credential labels in questions, but cannot reliably detect sensitive content in arbitrary files or speech. Review before sending. Document processing requires consent for each file. Deleting a finished job removes local extraction data and unlinks imported entries. Previously imported transactions, saved conversation snapshots and provider-side records are separate. Deletion clears the upload fingerprint, so check the ledger before uploading again. Active jobs must finish or expire first.

The API checks write origins and applies fixed one-minute windows by connecting IP in a single process. Limits are 120 total writes, 10 login attempts, 6 registrations, 15 demos, 10 uploads, 12 agent calls and 15 requests each for speech and legacy chat. Shared proxies may group callers. Limits reset on restart. Use shared edge limits and a retention policy before wider use. SQL parameters are hidden in SQLAlchemy errors, request validation omits rejected values, and the container disables Uvicorn access logging. Keep provider logging and debug traces off. Never paste credentials into issues or screenshots.

## Checks

In backend with the virtual environment active run `pytest -q`, `ruff check .`, `ruff format --check .` and `alembic check`. Tests migrate temporary SQLite files and mock Sarvam HTTP traffic. For migration rollback testing use only a disposable database since downgrade to base drops all application tables.

In frontend run `npm run lint`, `npx prettier --check app components lib` and `npm run build`. Serve a completed build with `npm start`.

Also run `npx tsc --noEmit` from frontend. From the root, the optional live Chromium test expects a fresh, locally hosted frontend on port 3004, the API on 18123 and a real API key. It sends synthetic material to Sarvam, uses credits, creates an isolated demo, verifies rows, imports them and deletes that demo's extraction. Use a WAV of the Hindi question in the demo script. On a Mac with the Lekha voice installed, generate it locally with the commands below. Use a separate Python environment for Playwright.

```sh
# Terminal one, with the migrated API already running
cd frontend
npm run build
npm start -- --hostname 127.0.0.1 --port 3004

# Terminal two, from the repository root
python3 -m venv /tmp/pg-browser
/tmp/pg-browser/bin/python -m pip install playwright
/tmp/pg-browser/bin/playwright install chromium
say -v Lekha -o /tmp/paisa-hi.aiff "क्या मैं अगले महीने पच्चीस हज़ार रुपये का फोन खरीद सकता हूँ?"
afconvert -f WAVE -d LEI16@16000 -c 1 /tmp/paisa-hi.aiff /tmp/paisa-hi.wav
/tmp/pg-browser/bin/python tests/live_journey.py --synthetic-hindi-wav /tmp/paisa-hi.wav
```

## Deployment runbook

Use the following steps only when ready to publish. No hosted instance is assumed. The configuration targets a single small API instance and PostgreSQL on Render, and a Next.js application on Vercel. Review the [Render Blueprint reference](https://render.com/docs/blueprint-spec), [free-tier limits](https://render.com/docs/free) and [Vercel external rewrites](https://vercel.com/docs/rewrites). Free Render Postgres expires after 30 days. Back up anything needed before expiry. Cold starts, proxy timeouts and service credits can interrupt demos. Check plan availability and costs before confirming anything.

| Variable | Location and value |
| --- | --- |
| DATABASE_URL | Backend only. Blueprint injects the private PostgreSQL URL. postgres:// and postgresql:// are normalised to the psycopg driver |
| POSTGRES_PASSWORD | Local Compose only. Must match the local DATABASE_URL credential |
| SARVAM_API_KEY | Backend secret. Use the Render secret input. Never set this in Vercel or in a build argument |
| SARVAM_TIMEOUT | Backend timeout in seconds per SDK request, default 20 |
| SECURE_COOKIE | true on HTTPS. false only for local HTTP |
| APP_ORIGIN | Exact public frontend origin, with https and no path. Blank locally allows localhost and 127.0.0.1 on 3000 and 3004. In secure mode blank rejects browser writes |
| PORT | Injected by Render. The API container defaults to 18123 |
| API_ORIGIN | Frontend build variable. Use the Render service HTTPS origin without /api or a trailing slash. Rebuild after changes |
| BUILD_STANDALONE | Frontend Docker build sets 1. Leave unset on Vercel |

1. Review the diff, secrets, license decision and synthetic images locally. Back up any existing database. After owner approval, push the reviewed branch to GitHub. Do not publish local environment files.
2. In Render choose New → Blueprint, connect the repository and select the branch containing root render.yaml. Review both free plans. Enter SARVAM_API_KEY as a secret. If the final frontend domain is unknown, use https://pending.invalid as APP_ORIGIN to block browser writes until step 4. Keep the database private. Apply only after reviewing cost and deployment settings.
3. The API Docker entrypoint runs `alembic upgrade head` before starting one Uvicorn process. Check the deployment log for migration success and open /api/health and /api/ready on the Render HTTPS URL. Both must return 200. Copy only the service origin. For a failed migration inspect the revision and restore a backup if needed. Never downgrade a populated database to base.
4. In Vercel choose Add New → Project, import the same repository and set Root Directory to frontend. Select Next.js. Set API_ORIGIN in Production to the service origin from step 3. Deploy with frontend/vercel.json. Copy the assigned production HTTPS origin into Render APP_ORIGIN and restart the API. Allow only the canonical site. The browser uses same-origin /api URLs through Next rewrites, so it needs no database or Sarvam keys.
5. Check /api/ready through the frontend in a private browser window. Choose Explore demo to seed a new synthetic profile. Verify document consent, extraction, review, Hindi audio, assistant streaming, comparison, goals, deletion and sign-out. Test microphone permission over HTTPS. Check errors and hosting limits if a long or large request fails. Use the one-page PDF for the demo.
6. For future releases redeploy the API manually with the reviewed migration first. The Blueprint disables automatic API deployments. Rebuild Vercel for frontend or API_ORIGIN changes. Keep a local demo ready if a service sleeps.

Build both images locally without secrets from the repository root. The frontend image embeds its API origin at build time. The default assumes a Docker network where the API service is named backend.

```sh
docker build -t paisaguard-api:day5 backend
docker build -t paisaguard-web:day5 frontend
```

No open-source license has been selected. The owner must approve licensing before adding a license file.
