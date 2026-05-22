# Copyright 2025-2026 LibreLane Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
"""
AI-powered LibreLane flow configuration optimizer.

Given the current flow configuration and the metrics achieved in the last run
(WNS, TNS, area, power, DRC counts, ...), asks an LLM to suggest improved
configuration parameters and explains the rationale for each change.

Helpers added in this module:
- ``optimize_flow_config`` — single-shot suggestion (existing API).
- ``write_optimized_config_with_diff`` — writes ``config.optimized.json``
  next to the user's config and returns a unified diff string for review.
- ``closed_loop_optimize`` — iterative metric-feedback loop (bounded by
  ``max_iters`` or convergence threshold).
"""

import difflib
import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from ._common import call_llm, parse_ai_json

SYSTEM_PROMPT = """\
You are an expert ASIC flow engineer who specialises in tuning LibreLane \
(OpenLane 2) flow configurations.

You will receive:
1. The design name.
2. The current LibreLane configuration as a JSON object.
3. The metrics achieved in the last run as a JSON object.  Common keys are:
   "wns" (worst negative slack, negative means violation), "tns" (total \
negative slack), "area_um2", "power_mw", "drc_errors", "lvs_errors".

Respond with a SINGLE JSON object whose keys are LibreLane configuration \
variable names.  Each value must itself be a JSON object with exactly two \
fields:
  "value"       - the new recommended value (any JSON type)
  "explanation" - a concise string (1-2 sentences) explaining why this change \
                  is expected to improve the design metrics

Only include parameters that you want to change; omit parameters that are \
already optimal.  Return ONLY the JSON object, no prose, no markdown fences.\
"""


def optimize_flow_config(
    design_name: str,
    current_config: dict,
    metrics: dict,
    *,
    api_key: Optional[str] = None,
    timeout: float = 60.0,
    model: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Suggest improved LibreLane flow configuration parameters.

    :param design_name: Human-readable design name (used as context for the LLM).
    :param current_config: The active LibreLane configuration dict.
    :param metrics: Achieved metrics from the last run.
    :param api_key: OpenRouter API key.
    :param timeout: HTTP request timeout in seconds.
    :param model: Override the default model.
    :returns: A dict mapping config variable names to
        ``{"value": <new_value>, "explanation": "<rationale>"}``.
    """
    user_message = (
        f"Design: {design_name}\n\n"
        f"Current configuration:\n"
        f"{json.dumps(current_config, indent=2, default=str)}\n\n"
        f"Achieved metrics:\n"
        f"{json.dumps(metrics, indent=2, default=str)}"
    )

    raw = call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        model=model,
        api_key=api_key,
        timeout=timeout,
        temperature=0.2,
    )

    try:
        suggestions = parse_ai_json(raw)
    except ValueError as e:
        raise ValueError(
            f"Model returned non-JSON config suggestions: {raw!r}"
        ) from e

    if not isinstance(suggestions, dict):
        raise ValueError(
            f"Expected a JSON object of config suggestions, got: "
            f"{type(suggestions).__name__}"
        )

    # Normalise: ensure every entry has the expected structure.
    normalised: Dict[str, Any] = {}
    for var_name, payload_val in suggestions.items():
        if isinstance(payload_val, dict) and "value" in payload_val:
            normalised[str(var_name)] = {
                "value": payload_val["value"],
                "explanation": str(payload_val.get("explanation", "")),
            }
        else:
            normalised[str(var_name)] = {"value": payload_val, "explanation": ""}

    return normalised


def write_optimized_config_with_diff(
    config_path: Path,
    suggestions: Dict[str, Any],
    *,
    out_path: Optional[Path] = None,
) -> Tuple[Path, str]:
    """
    Apply ``suggestions`` (from :func:`optimize_flow_config`) to the JSON file
    at ``config_path`` and write the result to ``config.optimized.json``
    (or ``out_path`` if supplied).

    Returns ``(written_path, unified_diff_text)``.
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    original = json.loads(config_path.read_text())
    if not isinstance(original, dict):
        raise ValueError(
            f"Cannot patch non-object config: {type(original).__name__}"
        )

    patched = dict(original)
    for var, payload in suggestions.items():
        patched[var] = payload.get("value", payload) if isinstance(payload, dict) else payload

    out = out_path or config_path.with_name(config_path.stem + ".optimized.json")
    out.write_text(json.dumps(patched, indent=2, sort_keys=True) + "\n")

    # Build unified diff
    a = json.dumps(original, indent=2, sort_keys=True).splitlines(keepends=True)
    b = json.dumps(patched, indent=2, sort_keys=True).splitlines(keepends=True)
    diff = "".join(
        difflib.unified_diff(
            a, b, fromfile=str(config_path), tofile=str(out), lineterm=""
        )
    )
    return out, diff


def closed_loop_optimize(
    design_name: str,
    initial_config: dict,
    run_flow: Callable[[Dict[str, Any]], Dict[str, Any]],
    *,
    max_iters: int = 5,
    convergence_threshold: float = 0.05,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    objective_key: str = "wns",
    minimise: bool = False,
) -> Dict[str, Any]:
    """
    Closed-loop optimisation: repeatedly call ``run_flow(config)``, feed
    metrics back to the AI, apply suggested config changes, re-run.
    Stops when ``max_iters`` is reached or when the relative improvement of
    ``objective_key`` is below ``convergence_threshold``.

    ``run_flow`` is a callable that takes the current config dict and returns
    the metrics dict from the last LibreLane flow run.

    :param objective_key: Metric name to track for convergence (default ``wns``).
    :param minimise: When True, lower values are better (e.g. ``area_um2``).
                     When False (default for ``wns``), higher values are better.
    :returns: dict with keys ``final_config``, ``final_metrics``, ``history``.
    """
    config = dict(initial_config)
    history = []
    last_obj = None

    for iteration in range(max_iters):
        metrics = run_flow(config)
        history.append({"iter": iteration, "config": dict(config), "metrics": dict(metrics)})

        obj = metrics.get(objective_key)
        if obj is None:
            break

        if last_obj is not None:
            denom = abs(last_obj) if last_obj != 0 else 1.0
            improvement = (last_obj - obj) / denom if minimise else (obj - last_obj) / denom
            if improvement < convergence_threshold:
                break

        suggestions = optimize_flow_config(
            design_name, config, metrics, api_key=api_key, model=model
        )
        if not suggestions:
            break

        for var, payload in suggestions.items():
            config[var] = payload.get("value", payload) if isinstance(payload, dict) else payload

        last_obj = obj

    return {
        "final_config": config,
        "final_metrics": history[-1]["metrics"] if history else {},
        "history": history,
    }
