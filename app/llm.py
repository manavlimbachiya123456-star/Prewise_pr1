import json
import time

import httpx
from pydantic import ValidationError

from . import config, offline
from .schemas import Qualification

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class LLMError(Exception):
    pass


def parse(raw: str) -> Qualification:
    """Repair the common failure (code fences or chatter around JSON), then validate."""
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in output")
    return Qualification.model_validate(json.loads(raw[start:end + 1]))


def call_gemini(prompt: str, model: str):
    res = httpx.post(
        URL.format(model=model),
        headers={"x-goog-api-key": config.get("GEMINI_API_KEY")},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}},
        timeout=30,
    )
    res.raise_for_status()
    body = res.json()
    usage = body.get("usageMetadata", {})
    text = body["candidates"][0]["content"]["parts"][0]["text"]
    tokens_out = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
    return text, usage.get("promptTokenCount", 0), tokens_out


def qualify(message: str, provider=None, model=None, version=None, retries=3):
    provider = provider or config.get("LLM_PROVIDER", "offline")
    model = model or config.get("GEMINI_MODEL", "gemini-3.1-flash-lite")
    version = version or config.get("PROMPT_VERSION", "v2")
    started = time.time()

    if provider == "offline":
        result = Qualification.model_validate(offline.extract(message))
        return result, {"model": "offline-rules", "prompt_version": "-", "cost_usd": 0.0,
                        "latency_ms": (time.time() - started) * 1000, "raw": result.model_dump_json()}

    with open(f"prompts/{version}.md", encoding="utf-8") as f:
        template = f.read()
    # Strip angle brackets so a lead cannot close the <lead> tag.
    safe = message.replace("<", " ").replace(">", " ")
    prompt = template.replace("{schema}", json.dumps(Qualification.model_json_schema())).replace("{message}", safe)

    error, cost, attempt_prompt = None, 0.0, prompt
    for attempt in range(retries):
        try:
            raw, tin, tout = call_gemini(attempt_prompt, model)
            cost += (tin * float(config.get("PRICE_IN", "0")) + tout * float(config.get("PRICE_OUT", "0"))) / 1e6
            result = parse(raw)
            return result, {"model": model, "prompt_version": version, "cost_usd": cost,
                            "latency_ms": (time.time() - started) * 1000, "raw": raw}
        except (ValueError, ValidationError, KeyError, IndexError) as e:
            error = e
            attempt_prompt = f"{prompt}\n\nYour previous reply was invalid: {str(e)[:300]}\nReturn corrected JSON only."
        except httpx.HTTPError as e:
            error = e
            if attempt < retries - 1:
                time.sleep(2 ** (attempt + 1))
    # Never include request headers here: they hold the API key.
    raise LLMError(f"{type(error).__name__}: {str(error)[:200]}")
