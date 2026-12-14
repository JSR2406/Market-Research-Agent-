"""Translate only versioned, server-owned UI copy; no arbitrary text or secrets."""
import asyncio
import json
import re
import time
from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from backend.core.sarvam_voice import BASE, get_key
from backend.core.voice_languages import REGIONAL_FALLBACK

router = APIRouter(prefix="/api/localization", tags=["localization"])
_DATA = json.loads((Path(__file__).resolve().parents[1] / "core" / "ui_dictionary.json").read_text(encoding="utf-8"))
_CACHE = {}
_LOCKS = {}
_RETRY_AFTER = {}
_LIMIT = asyncio.Semaphore(3)
_PLACEHOLDER = re.compile(r"\{\w+\}")
_LINE = re.compile(r"^\s*(\d+)\s*[.)：:]\s*(.*?)\s*$")

def parse_batch(translated: str, source: dict) -> dict:
    """Accept only correctly numbered lines with all original placeholders."""
    lines = {}
    for line in translated.splitlines():
        match = _LINE.match(line)
        if match:
            idx = int(match.group(1))
            if idx in lines:
                return {}
            lines[idx] = match.group(2)
    if set(lines) != set(range(1, len(source) + 1)):
        return {}
    return {key: lines[i] for i, (key, original) in enumerate(source.items(), 1)
            if lines[i] and sorted(_PLACEHOLDER.findall(lines[i])) == sorted(_PLACEHOLDER.findall(original))}

@router.get("/ui/{version}/{language}/{batch}")
async def ui_dictionary(version: str, language: str, batch: int):
    if version != _DATA["version"] or language not in REGIONAL_FALLBACK or not 0 <= batch < len(_DATA["chunks"]):
        raise HTTPException(404, "Unknown UI language or batch")
    cache_key = (language, batch)
    lock = _LOCKS.setdefault(cache_key, asyncio.Lock())
    async with lock:
        if cache_key not in _CACHE:
            if _RETRY_AFTER.get(cache_key, 0) > time.monotonic() or not get_key():
                raise HTTPException(503, "Translation temporarily unavailable")
            source = _DATA["chunks"][batch]
            prompt = "\n".join(f"{i}. {value.replace(chr(10), ' ')}" for i, value in enumerate(source.values(), 1))
            try:
                async with _LIMIT, httpx.AsyncClient(timeout=httpx.Timeout(18, connect=5)) as client:
                    resp = await client.post(BASE + "/translate", headers={"api-subscription-key": get_key()}, json={
                        "input": prompt, "source_language_code": "en-IN", "target_language_code": language,
                        "model": "sarvam-translate:v1", "mode": "formal", "numerals_format": "international"})
                    resp.raise_for_status()
                translations = parse_batch(resp.json()["translated_text"], source)
                if not translations:
                    raise ValueError("Invalid translated batch")
                _CACHE[cache_key] = translations
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                _RETRY_AFTER[cache_key] = time.monotonic() + 180
                raise HTTPException(503, "Translation temporarily unavailable")
        data = _CACHE[cache_key]
        return JSONResponse({"strings": data, "complete": len(data) == len(_DATA["chunks"][batch])},
                            headers={"Cache-Control": "public, max-age=86400"})
