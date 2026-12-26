# PaisaGuard AI

PaisaGuard AI helps you track spending and savings in Indian rupees. Explore a synthetic Indian household ledger, manage transactions and ask about the selected month's figures.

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
uvicorn main:app --host 127.0.0.1 --port 18123
```

Alternatively point DATABASE_URL in backend/.env to an empty local PostgreSQL database using the postgresql+psycopg driver and skip Docker. For chat and document extraction, set SARVAM_API_KEY in the project root .env and restart FastAPI. The dashboard uses sarvam-105b. FastAPI also accepts a nonempty backend/.env override. Process environment variables take precedence. Keep keys out of the frontend. SARVAM_TIMEOUT defaults to 20 seconds. Enable SECURE_COOKIE for HTTPS.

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
3. Open AI assistant and ask “How much did I save?” With a valid key, expect ₹12,500.00 on an unchanged demo. Without a key the server returns 503 and setup guidance. Only send synthetic questions.
4. Sign out and create an account with an email and at least ten password characters. The new ledger should be empty.

## Documents and Money leaks

For an existing installation, update packages with `python -m pip install -r requirements.txt` and run `alembic upgrade head` in the activated backend environment before restarting the API. No separate worker is needed.

1. Choose **Explore demo → Documents → Download demo statement**. The synthetic Aranya Demo Bank PDF contains 19 December 2026 entries. Keep it open for comparison.
2. Select **Bank statement**, drop the PDF or choose it, then click **Upload & extract**. Uploading sends the file to Sarvam. Unknown merchant descriptions may also go to Sarvam 105B for category suggestions. Use synthetic data only for demos.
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

Argon2 passwords and one hashed, revocable 12-hour session per user back an HttpOnly SameSite Strict cookie. Queries filter by owner and PostgreSQL composite foreign keys enforce ownership. Demo ledgers persist after sign-out. This local prototype loads each user's ledger in memory and has no automated demo cleanup or abuse throttling. Keep it local pending production hardening.

## Checks

In backend with the virtual environment active run `pytest -q`, `ruff check .`, `ruff format --check .` and `alembic check`. Tests migrate temporary SQLite files and mock Sarvam HTTP traffic. For migration rollback testing use only a disposable database since downgrade to base drops all application tables.

In frontend run `npm run lint`, `npx prettier --check app components lib` and `npm run build`. Serve a completed build with `npm start`.
