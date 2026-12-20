import json
import os
import re
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from backend.state_machine import Language

PROMPTS = {
    "hi": (
        "ग्राहक ने भुगतान संबंधी आपत्ति या चिंता जताई है। "
        "एक संक्षिप्त, विनम्र हिंदी उत्तर दें। कोई भुगतान स्थिति न गढ़ें, "
        "धमकी न दें, और ग्राहक से संवेदनशील जानकारी न मांगें।"
    ),
    "mr": (
        "ग्राहकाने पेमेंटबद्दल चिंता किंवा आक्षेप व्यक्त केला आहे. "
        "संक्षिप्त, नम्र मराठी उत्तर द्या. पेमेंटची स्थिती बनवू नका, "
        "धमकी देऊ नका आणि संवेदनशील माहिती मागू नका."
    ),
    "en": (
        "The customer has raised a payment concern or dispute. Give one brief, "
        "empathetic English reply. Do not invent payment facts, threaten the "
        "customer, or ask for sensitive information."
    ),
}


class GeminiError(Exception):
    pass


def generate_objection_reply(language: Language) -> Optional[str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", model):
        raise GeminiError("GEMINI_MODEL contains unsupported characters.")

    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe='')}:generateContent",
        data=json.dumps(
            {
                "contents": [{"parts": [{"text": PROMPTS[language]}]}],
                "generationConfig": {"temperature": 0.3, "maxOutputTokens": 128},
            }
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise GeminiError(f"Gemini request failed with HTTP {error.code}.") from None
    except (URLError, TimeoutError) as error:
        raise GeminiError("Gemini service could not be reached.") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise GeminiError("Gemini returned an invalid response.") from error

    try:
        text = result["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise GeminiError("Gemini response did not contain generated text.") from error
    if not text:
        raise GeminiError("Gemini returned an empty response.")
    return text
