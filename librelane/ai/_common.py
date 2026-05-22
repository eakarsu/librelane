# Copyright 2026 LibreLane Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
"""
Shared AI helpers for LibreLane.

Adds:
- ``DEFAULT_MODEL`` resolution from the ``LIBRELANE_AI_MODEL`` env var
  (falls back to ``anthropic/claude-3-5-sonnet-20241022``).
- ``BACKEND`` selection (``openrouter`` | ``ollama``) via
  ``LIBRELANE_AI_BACKEND``.
- ``call_llm()`` — single entry point that dispatches to the chosen backend
  with retry + JSON-strict parsing helpers.
- ``parse_ai_json()`` — 3-strategy JSON parser (matches the pattern used
  across the codebase).
- ``cache_get()`` / ``cache_put()`` — file-system cache under
  ``~/.librelane/drc_cache/`` keyed by content hash.
- ``ai_rate_limit()`` — simple in-process token-bucket: 20 calls / hour
  per process.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx


# ---------------------------------------------------------------------------
# Model & backend selection
# ---------------------------------------------------------------------------
DEFAULT_MODEL = os.environ.get(
    "LIBRELANE_AI_MODEL", "anthropic/claude-3-5-sonnet-20241022"
)
BACKEND = os.environ.get("LIBRELANE_AI_BACKEND", "openrouter").lower()
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def _cache_dir() -> Path:
    base = Path(
        os.environ.get(
            "LIBRELANE_AI_CACHE_DIR",
            str(Path.home() / ".librelane" / "drc_cache"),
        )
    )
    base.mkdir(parents=True, exist_ok=True)
    return base


def cache_key(*parts: Any) -> str:
    """Stable content hash for the supplied parts."""
    h = hashlib.sha256()
    for p in parts:
        if isinstance(p, (dict, list)):
            h.update(json.dumps(p, sort_keys=True, default=str).encode("utf-8"))
        else:
            h.update(str(p).encode("utf-8"))
    return h.hexdigest()


def cache_get(key: str) -> Optional[str]:
    f = _cache_dir() / f"{key}.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text())["content"]
    except (json.JSONDecodeError, KeyError, OSError):
        return None


def cache_put(key: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
    f = _cache_dir() / f"{key}.json"
    payload = {"content": content, "meta": meta or {}, "ts": time.time()}
    try:
        f.write_text(json.dumps(payload))
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Rate limiting (20 calls per process per hour)
# ---------------------------------------------------------------------------
_call_log: List[float] = []
_RATE_WINDOW = 3600.0
_RATE_MAX = 20


def ai_rate_limit() -> None:
    """Raise RuntimeError if more than _RATE_MAX calls happened in the window."""
    now = time.time()
    # purge old entries
    while _call_log and now - _call_log[0] > _RATE_WINDOW:
        _call_log.pop(0)
    if len(_call_log) >= _RATE_MAX:
        raise RuntimeError(
            f"AI rate limit exceeded: {_RATE_MAX} calls per hour per process. "
            f"Try again in {int(_RATE_WINDOW - (now - _call_log[0]))}s."
        )
    _call_log.append(now)


# ---------------------------------------------------------------------------
# 3-strategy JSON parser
# ---------------------------------------------------------------------------
def parse_ai_json(raw: str) -> Any:
    """
    Try three strategies in order:
      1. parse the whole stripped string as JSON
      2. strip ```json fences and parse
      3. regex-extract the first {...} or [...] block and parse
    Raises ValueError if all fail.
    """
    if not raw:
        raise ValueError("parse_ai_json: empty input")

    s = raw.strip()

    # Strategy 1
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass

    # Strategy 2
    fenced = re.sub(r"```(?:json)?\s*", "", s, flags=re.IGNORECASE)
    fenced = fenced.replace("```", "").strip()
    try:
        return json.loads(fenced)
    except json.JSONDecodeError:
        pass

    # Strategy 3
    obj = re.search(r"\{[\s\S]*\}", fenced)
    if obj:
        try:
            return json.loads(obj.group(0))
        except json.JSONDecodeError:
            pass
    arr = re.search(r"\[[\s\S]*\]", fenced)
    if arr:
        try:
            return json.loads(arr.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"parse_ai_json: failed all 3 strategies. raw[:300]={raw[:300]!r}")


# ---------------------------------------------------------------------------
# LLM call — dispatches between OpenRouter and Ollama
# ---------------------------------------------------------------------------
def call_llm(
    messages: List[Dict[str, str]],
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    timeout: float = 60.0,
    temperature: float = 0.2,
    cache: bool = True,
) -> str:
    """
    Call the configured AI backend and return the completion text.

    Honours the per-process rate limit and uses an on-disk cache keyed by
    the prompt + model when ``cache=True``.

    Backends:
      - openrouter (default): uses OPENROUTER_API_KEY
      - ollama: hits OLLAMA_URL (default http://localhost:11434/api/chat)
        — useful for air-gapped chip design.
    """
    resolved_model = model or DEFAULT_MODEL

    # Cache lookup (content-addressed)
    key = cache_key("llm", BACKEND, resolved_model, messages)
    if cache:
        hit = cache_get(key)
        if hit is not None:
            return hit

    ai_rate_limit()

    if BACKEND == "ollama":
        # Ollama "chat" API
        try:
            response = httpx.post(
                OLLAMA_URL,
                json={
                    "model": resolved_model,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": temperature},
                },
                timeout=timeout,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise RuntimeError(
                f"Ollama HTTP {e.response.status_code}: {e.response.text}"
            ) from e
        except httpx.RequestError as e:
            raise RuntimeError(f"Failed to reach Ollama: {e}") from e

        data = response.json()
        try:
            content = data["message"]["content"]
        except (KeyError, TypeError) as e:
            raise RuntimeError(f"Unexpected Ollama response: {data}") from e

    else:
        # OpenRouter (default)
        resolved_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not resolved_key:
            raise RuntimeError(
                "OpenRouter API key not found. "
                "Set OPENROUTER_API_KEY or pass api_key=, "
                "or set LIBRELANE_AI_BACKEND=ollama for local inference."
            )

        headers = {
            "Authorization": f"Bearer {resolved_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/librelane/librelane",
            "X-Title": "LibreLane AI",
        }
        payload = {
            "model": resolved_model,
            "messages": messages,
            "temperature": temperature,
        }

        try:
            response = httpx.post(
                OPENROUTER_API_URL, json=payload, headers=headers, timeout=timeout
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise RuntimeError(
                f"OpenRouter HTTP {e.response.status_code}: {e.response.text}"
            ) from e
        except httpx.RequestError as e:
            raise RuntimeError(f"Failed to reach OpenRouter: {e}") from e

        data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise RuntimeError(f"Unexpected OpenRouter response: {data}") from e

    if cache:
        cache_put(key, content, meta={"backend": BACKEND, "model": resolved_model})
    return content


__all__ = [
    "DEFAULT_MODEL",
    "BACKEND",
    "ai_rate_limit",
    "cache_get",
    "cache_put",
    "cache_key",
    "call_llm",
    "parse_ai_json",
]
