# Copyright 2025-2026 LibreLane Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
"""
AI-powered DRC violation explainer.

Uses an LLM via OpenRouter (or Ollama for offline use) to convert opaque
DRC rule names and violation metadata into plain-English explanations
with actionable fix suggestions.

Disk caching is enabled by default — repeated runs of identical violations
are served from ``~/.librelane/drc_cache/`` for free, even offline.
"""

import json
from typing import Optional

from ._common import call_llm, cache_key, cache_get, cache_put

SYSTEM_PROMPT = (
    "You are an expert EDA engineer. Explain this DRC (Design Rule Check) "
    "violation in plain English and suggest how to fix it."
)


def explain_drc_violation(
    rule_name: str,
    violation_details: dict,
    *,
    api_key: Optional[str] = None,
    timeout: float = 30.0,
    model: Optional[str] = None,
    use_cache: bool = True,
) -> str:
    """
    Explain a DRC violation in plain English using an LLM.

    :param rule_name: The DRC rule identifier (e.g. ``"metal1.width"``).
    :param violation_details: A dict with any additional context, such as
        ``{"layer": "metal1", "required": "0.14um", "actual": "0.10um",
           "location": "(x=12.5, y=7.3)", "tool": "magic"}``.
    :param api_key: OpenRouter API key. Falls back to ``OPENROUTER_API_KEY``
        env var. Ignored when ``LIBRELANE_AI_BACKEND=ollama``.
    :param timeout: HTTP request timeout in seconds.
    :param model: Override the default model
        (default ``LIBRELANE_AI_MODEL`` env or ``anthropic/claude-3-5-sonnet-20241022``).
    :param use_cache: When True (default), reuse cached explanations for
        identical (rule_name, violation_details) tuples.
    :returns: A human-readable explanation with fix suggestions.
    :raises RuntimeError: When the API key is missing or the request fails.
    """
    user_message = (
        f"DRC Rule: {rule_name}\n"
        f"Violation Details:\n{json.dumps(violation_details, indent=2, default=str)}"
    )

    # Direct cache hit by violation content (separate from llm-level cache).
    key = cache_key("drc_explainer", rule_name, violation_details)
    if use_cache:
        hit = cache_get(key)
        if hit is not None:
            return hit

    explanation = call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        model=model,
        api_key=api_key,
        timeout=timeout,
        temperature=0.2,
        cache=False,  # we cache at the explainer level
    ).strip()

    if use_cache:
        cache_put(key, explanation, meta={"rule": rule_name})
    return explanation
