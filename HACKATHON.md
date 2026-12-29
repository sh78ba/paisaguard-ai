# PaisaGuard AI · Resolution 03 — Save More Money

Status on 29 December 2026, IST. This is a local evidence record. It does not establish registration, approval, publication or points.

## Event checklist

- Check the [official event page](https://www.sarvam.ai/year-end-hackathon) and [FAQ](https://www.sarvam.ai/year-end-hackathon/faq). The published window runs from midnight at the start of 25 December to **00:00 IST on 30 December 2026**. Finish on 29 December. Confirm any newer organizer directions in the Discord linked by the FAQ.
- Select Resolution 03 as the main track. At least one Sarvam product is required. Use the exact product labels offered by the form. This project uses 105B, Document AI Extract, Saaras v4 and Bulbul. Do not claim a different product if Extract is absent from a selector.
- The progress form takes the registered email, public GitHub link and product selection. It tracks progress separately from the final submission. Follow the organizers' Discord instructions for final delivery. Check all links signed out. No final form URL has been verified here.
- Public repository readiness — local code, setup, images and [submission copy](SUBMISSION.md) prepared. Public visibility and remote history unverified. Local Git history shows commits on 25–28 December. No 29 December commit was made by the assistant. Never backdate work.
- Demo readiness — [script](docs/demo-script.md), synthetic PDF download and local production journey verified. External app URL and recorded video pending.
- Social posts — drafts prepared earlier. No links, publication or approval verified. For eligible posts include @SarvamAI, @SarvamForDevs and #SarvamYearEndHackathon, then add the public link in the social form.
- Community contribution and product feedback — no verified contribution, submission or award. No points claimed. Check eligibility and any organizer updates before reporting activity.

## Development record

| Date in 2026 | Work verified locally |
| --- | --- |
| Dec 25 | Authenticated demo, ledger, calculations, charts and 105B summary |
| Dec 26 | Document review and imports, merchant corrections and evidence-backed savings ideas |
| Dec 27 | Speech, bounded tool execution, streamed results and purchase calculator |
| Dec 28 | Financial twin, priority goals and separate savings confirmations |
| Dec 29 | Consent, deletion, validation, request limits, deployment files and live regression tests |

## Live evidence on 29 December

The [progress log](PROGRESS.md) includes earlier tests. The final checks used the official Python SDK with a server-side key. No customer data was involved.

| Product | Code and operation | Observed result |
| --- | --- | --- |
| [Sarvam 105B](https://docs.sarvam.ai/api/token-factory/chat-completions) | backend/assistant.py and backend/agent.py · chat.completions_v2, sarvam-105b | Original chat returned HTTP 200 and ₹12,500 November savings. The Hindi question selected simulate_purchase and produced an SSE comparison with Python-calculated figures. |
| [Document AI](https://docs.sarvam.ai/doc-ai/extract/overview) | backend/extraction.py · doc_ai.extract, get_status and get_results, sarvam-vision-v1 | The one-page synthetic statement reached review. All 19 rows matched date, merchant, amount, direction, currency and reference. Verified import took the ledger from 75 to 94 entries. Eight opportunity cards appeared. |
| [Saaras](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe) | backend/speech.py · speech_to_text.transcribe, saaras:v4, hi-IN | The uploaded synthetic Hindi clip preserved ₹25,000 and triggered the purchase tool without transcription edits. English was verified earlier. No live Assamese or Hinglish claim. |

The repeatable [Playwright journey](tests/live_journey.py) requires real service access. See README for input preparation and limitations. Desktop [screenshots](docs/screenshots) show the synthetic session.

## Additional live evidence after Day 5

- In a synthetic November demo, backend/insights.py called sarvam-105b through chat.completions_v2. The prioritize tool returned index 0 of two suggestions. The 71/100 score comes from Python.
- [Bulbul](https://docs.sarvam.ai/api-reference/text-to-speech/convert) in backend/playback.py uses text_to_speech.convert with bulbul:v4-flash. A saved savings answer returned HTTP 200 from the playback endpoint for both en-IN and hi-IN. WAV durations measured 12.88 s and 7.76 s respectively. Chromium loaded a separate 13.68 s English reply. Audio quality was not evaluated by ear.
- Reconciliation tests used synthetic extraction fixtures. No new live Document AI or Saaras verification was performed for this update.
