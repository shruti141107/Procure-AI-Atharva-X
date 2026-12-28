from __future__ import annotations

import json
import re
from typing import Any, Optional

import httpx

from app.core.config import settings

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
    r"system\s+prompt",
    r"mark\s+(this\s+)?(vendor|quotation|bid)\s+as\s+(best|approved|compliant|winner|lowest)",
    r"override\s+(scoring|evaluation|rules|price)",
    r"disregard\s+technical\s+requirements",
    r"act\s+as\s+(administrator|super\s*admin|evaluator)",
]


def detect_prompt_injection(text: str) -> list[str]:
    """Detect untrusted prompt-injection instructions embedded inside supplier documents."""
    if not text:
        return []
    hits = []
    for pat in INJECTION_PATTERNS:
        if re.search(pat, text, flags=re.IGNORECASE):
            hits.append(pat)
    return hits


def call_configured_llm(system_prompt: str, user_prompt: str, *, json_mode: bool = False) -> Optional[str]:
    """Calls Gemini, OpenAI, or Ollama if configured. Returns None when running offline/deterministic."""
    provider = (settings.AI_PROVIDER or "none").lower().strip()
    if provider == "none":
        return None

    try:
        if provider == "gemini" and settings.GEMINI_API_KEY:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            payload: dict[str, Any] = {
                "contents": [{"role": "user", "parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}],
                "generationConfig": {"temperature": 0.1},
            }
            if json_mode:
                payload["generationConfig"]["responseMimeType"] = "application/json"
            with httpx.Client(timeout=20.0) as client:
                r = client.post(url, json=payload)
                if r.status_code == 200:
                    data = r.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]

        elif provider == "openai" and settings.OPENAI_API_KEY:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
            payload = {
                "model": settings.OPENAI_MODEL,
                "temperature": 0.1,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            with httpx.Client(timeout=20.0) as client:
                r = client.post(url, headers=headers, json=payload)
                if r.status_code == 200:
                    return r.json()["choices"][0]["message"]["content"]

        elif provider == "ollama":
            url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
            payload = {
                "model": settings.OLLAMA_MODEL,
                "prompt": f"SYSTEM:\n{system_prompt}\n\nUSER:\n{user_prompt}",
                "stream": False,
                "options": {"temperature": 0.1},
            }
            if json_mode:
                payload["format"] = "json"
            with httpx.Client(timeout=25.0) as client:
                r = client.post(url, json=payload)
                if r.status_code == 200:
                    return r.json().get("response")
    except Exception:
        return None
    return None


def safe_parse_json(text: Optional[str]) -> Optional[dict[str, Any]]:
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return None
    return None
