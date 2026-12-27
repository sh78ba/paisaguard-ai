import wave
from io import BytesIO
from typing import Literal

import httpx
from fastapi import HTTPException
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from db import settings

Language = Literal["Auto", "English", "Hindi", "Hinglish", "Assamese"]
CODES = {
    "Auto": "unknown",
    "English": "en-IN",
    "Hindi": "hi-IN",
    "Hinglish": "hi-IN",
    "Assamese": "as-IN",
}
LIMIT = 960044


def validate(data):
    try:
        with wave.open(BytesIO(data)) as audio:
            n = audio.getnframes()
            if (
                len(data) > LIMIT
                or audio.getframerate() != 16000
                or audio.getnchannels() != 1
                or audio.getsampwidth() != 2
                or not 1 <= n <= 480000
                or len(audio.readframes(n)) != 2 * n
            ):
                raise ValueError
    except (ValueError, EOFError, wave.Error):
        raise HTTPException(
            422, "Choose up to 30 seconds of 16 kHz mono PCM WAV audio."
        ) from None


def transcribe(data, language, client=None):
    validate(data)
    if client is None:
        if not settings.sarvam_api_key:
            raise HTTPException(
                503, "Set SARVAM_API_KEY on the server to enable voice."
            )
        client = SarvamAI(
            api_subscription_key=settings.sarvam_api_key.get_secret_value(),
            timeout=settings.sarvam_timeout,
        )
    try:
        result = client.speech_to_text.transcribe(
            file=("question.wav", data, "audio/wav"),
            model="saaras:v4",
            language_code=CODES[language],
            mode="codemix" if language == "Hinglish" else "transcribe",
            request_options={"max_retries": 0},
        )
        text = result.transcript.strip()
        if not text or len(text) > 800:
            raise HTTPException(422, "Try again with a short, clear question.")
        return {"transcript": text, "language": result.language_code}
    except ApiError as exc:
        if exc.status_code == 429:
            raise HTTPException(429, "Voice service busy. Retry in a minute.") from None
        raise HTTPException(
            502, "Saaras could not transcribe this recording."
        ) from None
    except httpx.TimeoutException:
        raise HTTPException(504, "Voice transcription timed out.") from None
    except (ValueError, AttributeError, TypeError, httpx.HTTPError):
        raise HTTPException(502, "Invalid speech response. Please retry.") from None
