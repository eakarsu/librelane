# Copyright 2025-2026 LibreLane Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
"""
AI-powered timing closure assistant.

Parses timing violation data (setup/hold slack, critical paths, corner
information) and asks an LLM to suggest concrete OpenROAD/LibreLane fixes.
"""

import json
from typing import Any, Dict, List, Optional

from ._common import call_llm, parse_ai_json

SYSTEM_PROMPT = """\
You are an expert VLSI design engineer specialising in static timing analysis \
and timing closure for digital ASIC flows (OpenROAD / LibreLane).

When given a timing report, respond with a JSON array where every element is an \
object with exactly these keys:
  "path"                 - string: affected path or net name (use "global" when \
                            the suggestion is not path-specific)
  "violation_type"       - string: "setup", "hold", "max_cap", "max_slew", or "other"
  "suggestion"           - string: a concrete, actionable fix (e.g. buffer insertion, \
                            gate sizing, floorplan change, SDC constraint adjustment)
  "estimated_improvement" - string: qualitative or quantitative estimate of improvement \
                             (e.g. "+50 ps slack", "10-20% WNS improvement")

Return ONLY the JSON array, no prose, no markdown fences.\
"""


def _build_timing_context(timing_report: dict) -> str:
    lines: List[str] = ["=== Timing Report ==="]

    scalar_keys = [
        ("wns", "Worst Negative Slack"),
        ("tns", "Total Negative Slack"),
        ("setup_violations", "Setup Violations"),
        ("hold_violations", "Hold Violations"),
        ("max_cap_violations", "Max Cap Violations"),
        ("max_slew_violations", "Max Slew Violations"),
    ]
    for key, label in scalar_keys:
        if key in timing_report:
            lines.append(f"{label}: {timing_report[key]}")

    if "corners" in timing_report:
        lines.append(f"Corners: {', '.join(str(c) for c in timing_report['corners'])}")

    if "critical_paths" in timing_report:
        paths: List[Any] = timing_report["critical_paths"]
        lines.append(f"\nCritical Paths ({len(paths)} shown):")
        for i, path in enumerate(paths[:10], start=1):
            if isinstance(path, dict):
                startpoint = path.get("startpoint", "?")
                endpoint = path.get("endpoint", "?")
                slack = path.get("slack", "?")
                corner = path.get("corner", "?")
                vtype = path.get("violation_type", "?")
                lines.append(
                    f"  [{i}] {startpoint} -> {endpoint} | slack={slack} "
                    f"| corner={corner} | type={vtype}"
                )
            else:
                lines.append(f"  [{i}] {path}")

    known_keys = {
        "wns", "tns", "setup_violations", "hold_violations",
        "max_cap_violations", "max_slew_violations", "corners", "critical_paths",
    }
    extra = {k: v for k, v in timing_report.items() if k not in known_keys}
    if extra:
        lines.append("\nAdditional context:")
        lines.append(json.dumps(extra, indent=2, default=str))

    return "\n".join(lines)


def suggest_timing_fixes(
    timing_report: dict,
    *,
    api_key: Optional[str] = None,
    timeout: float = 60.0,
    model: Optional[str] = None,
) -> List[Dict[str, str]]:
    """
    Suggest timing fixes for a set of timing violations.
    """
    context = _build_timing_context(timing_report)

    raw = call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": context},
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
            f"Model returned non-JSON timing suggestions: {raw!r}"
        ) from e

    if not isinstance(suggestions, list):
        raise ValueError(
            f"Expected a JSON array of suggestions, got: {type(suggestions).__name__}"
        )

    required_defaults = {
        "path": "global",
        "violation_type": "other",
        "suggestion": "",
        "estimated_improvement": "unknown",
    }
    normalised: List[Dict[str, str]] = []
    for item in suggestions:
        if not isinstance(item, dict):
            continue
        entry: Dict[str, str] = {
            k: str(item.get(k, default)) for k, default in required_defaults.items()
        }
        normalised.append(entry)

    return normalised
