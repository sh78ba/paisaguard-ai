"""Read only a saved, owner-scoped answer. No arbitrary TTS input."""

import base64
from typing import Literal

import httpx
from fastapi import HTTPException
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from assistant import money
from db import settings

Language = Literal["English", "Hindi"]


def hindi(result):
    tool = result["tool"]
    r = result["data"]
    if tool == "simulate_purchase":
        if r.get("needs_price"):
            return "कृपया सामान का नाम और कीमत बताएं।"
        if r["feasible"] is None:
            return "फैसले के लिए आय और खर्च का पूरा विवरण चाहिए।"
        decision = "यह विकल्प बजट में है।" if r["feasible"] else "यह विकल्प बजट से बाहर है।"
        return f"{decision} नकद खरीद के बाद {money(r['cash']['remaining'])} बचेंगे। मासिक किस्त {money(r['loan']['emi'])} और कुल ब्याज {money(r['loan']['interest'])} है।"
    if tool in ("get_financial_summary", "calculate_cash_flow"):
        return f"आय {money(r['income'])}, खर्च {money(r['expenses'])} और शुद्ध बचत {money(r['surplus'])} है।"
    if tool == "simulate_financial_scenario":
        last = r["modified"]["rows"][-1]
        return f"इस अनुमान में अंतिम शेष {money(last['balance'])} है। बचत में बदलाव {money(last['difference'])} है।"
    if tool == "calculate_emi":
        return f"मासिक किस्त {money(r['emi'])} और ब्याज {money(r['interest'])} है।"
    if tool == "calculate_goal_completion":
        return f"हर महीने {money(r['required'])} बचाने होंगे। अभी क्षमता {money(r['capacity'])} है।"
    if tool == "generate_savings_plan":
        return f"संभावित बचत {money(r['potential'])} है। आपने {money(r['confirmed'])} बचत की पुष्टि की है।"
    if tool == "compare_monthly_spending":
        return f"इस महीने खर्च {money(r['current'])} है।"
    if tool == "get_spending_by_category":
        return f"कुल शुद्ध खर्च {money(sum(r.values()))} है।"
    return f"आपके सवाल से जुड़ी {len(r)} प्रविष्टियाँ मिलीं। विवरण स्क्रीन पर हैं।"


def audio(turn, language, client=None):
    if client is None:
        if not settings.sarvam_api_key:
            raise HTTPException(503, "Bulbul is not configured.")
        client = SarvamAI(
            api_subscription_key=settings.sarvam_api_key.get_secret_value(),
            timeout=settings.sarvam_timeout,
        )
    is_hi = language == "Hindi"
    text = " ".join(map(hindi, turn.results)) if is_hi else turn.answer
    if not 0 < len(text) <= 2500:
        raise HTTPException(422, "Try a shorter answer for playback.")
    try:
        result = client.text_to_speech.convert(
            text=text,
            language_code="hi-IN" if is_hi else "en-IN",
            speaker="shubh_hi_ecomm" if is_hi else "simran_en_customer",
            model="bulbul:v4-flash",
            output_audio_codec="wav",
            request_options={"max_retries": 0},
        )
        data = base64.b64decode(result.audios[0], validate=True)
        if data[:4] != b"RIFF" or data[8:12] != b"WAVE" or len(data) <= 44:
            raise ValueError
        return data
    except ApiError as e:
        if e.status_code == 429:
            raise HTTPException(429, "Bulbul is busy. Retry in a minute.") from None
        raise HTTPException(502, "Bulbul could not generate audio.") from None
    except httpx.TimeoutException:
        raise HTTPException(504, "Playback timed out.") from None
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, IndexError):
        raise HTTPException(502, "Could not read Bulbul audio.") from None
