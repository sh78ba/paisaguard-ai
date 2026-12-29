# PaisaGuard AI

**Resolution 03 — Save More Money**

PaisaGuard helps Indian households see what a purchase or a change in income could mean for their next few months.

## Problem

A balance can look healthy on payday even when rent, EMIs and other commitments leave little room for a purchase. Statements show what happened. People still have to work out what they can change.

## How it works

A user reviews statement entries, checks repeated charges and asks a question by voice. For a phone purchase, PaisaGuard compares cash, saving up and EMI. The financial twin then shows what would happen to cash and goals if income stopped or rent rose.

We designed it for salaried households, students and people with uneven income. Every savings suggestion has evidence. Marking an action complete never credits the ledger. A separate confirmation records savings the user actually observed.

## Technology

Sarvam Document AI extracts entries. Saaras v4 turns speech into editable text. Bulbul reads verified answers aloud in English or summarises them in Hindi on request. Sarvam 105B selects validated tools and organises explanations. FastAPI runs the calculations in Python using integer paise and Decimal. PostgreSQL stores owner-scoped data. Next.js and Recharts display the comparisons.

## Potential impact and limits

A person can spot a repeated bill and test the effect of changing it before committing money. We have verified a synthetic workflow. We have no measured real-world savings outcomes. Forecasts repeat selected assumptions, extraction requires review, and the interface and explanations are in English. This is a demonstration with no bank connection or payment capability.

## Links to replace before submission

- GitHub — [PUBLIC_REPOSITORY_URL]
- Live application — [DEPLOYMENT_URL]
- Demo video — [DEMO_VIDEO_URL]
