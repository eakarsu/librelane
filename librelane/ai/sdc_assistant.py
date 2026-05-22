# Copyright 2026 LibreLane Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
"""
AI-generated initial SDC constraints.

Useful for newcomers running the Classic flow on a brand-new design — the
LLM ingests Verilog/SystemVerilog source and a clock-tree description and
emits a starter ``.sdc`` with rationale comments.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Optional

from ._common import call_llm, parse_ai_json


SYSTEM_PROMPT = """\
You are a Senior ASIC Backend Engineer. Given a Verilog/SystemVerilog \
design and a description of its clock tree, produce a starter Synopsys \
Design Constraints (SDC) file.

Rules:
- Emit ONLY a JSON object with two keys:
    "sdc"     - a string containing the full SDC body (use \\n for newlines)
    "notes"   - an array of strings explaining each major constraint
- The SDC must include: create_clock for every clock, set_input_delay /
  set_output_delay for every IO, and set_max_fanout / set_max_capacitance
  defaults that are safe for the named PDK.
- Add a top-of-file comment block with the design name, derived clocks,
  and the assumptions made.
- Do not invent ports that are not visible in the source.
"""


def _read_sources(rtl_paths: Iterable[Path]) -> str:
    """Concatenate up to ~30k chars of RTL source for prompt context."""
    chunks = []
    total = 0
    for p in rtl_paths:
        try:
            text = Path(p).read_text(errors="ignore")
        except OSError:
            continue
        chunks.append(f"// === {p} ===\n{text}")
        total += len(text)
        if total > 30_000:
            break
    return "\n\n".join(chunks)


def generate_initial_sdc(
    design_name: str,
    rtl_paths: Iterable[Path],
    clocks: list[dict],
    *,
    pdk: str = "sky130A",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    timeout: float = 60.0,
) -> dict:
    """
    Produce an initial SDC for ``design_name``.

    :param design_name: Top module name.
    :param rtl_paths: Iterable of paths to ``.v`` / ``.sv`` files.
    :param clocks: A list of clock dicts, each with at least ``name`` and
        ``period_ns`` (e.g. ``[{"name":"clk","period_ns":10,"port":"clk"}]``).
    :param pdk: Target PDK identifier.
    :param api_key: OpenRouter API key.
    :param model: Override the default model.
    :param timeout: HTTP request timeout in seconds.
    :returns: ``{"sdc": "...", "notes": [...]}``
    """
    rtl_text = _read_sources(rtl_paths)
    user = (
        f"Design name: {design_name}\n"
        f"Target PDK: {pdk}\n"
        f"Clocks:\n{json.dumps(clocks, indent=2)}\n\n"
        f"RTL sources:\n```\n{rtl_text}\n```"
    )

    raw = call_llm(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
        ],
        model=model,
        api_key=api_key,
        timeout=timeout,
        temperature=0.1,
    )

    parsed = parse_ai_json(raw)
    if not isinstance(parsed, dict) or "sdc" not in parsed:
        raise ValueError(f"AI did not return a valid SDC payload: {raw[:300]}")

    return {
        "sdc": str(parsed.get("sdc", "")),
        "notes": list(parsed.get("notes", [])),
    }


def write_initial_sdc(
    design_name: str,
    rtl_paths: Iterable[Path],
    clocks: list[dict],
    out_path: Path,
    *,
    pdk: str = "sky130A",
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> Path:
    """Generate an SDC and write it to ``out_path``. Returns ``out_path``."""
    payload = generate_initial_sdc(
        design_name, rtl_paths, clocks, pdk=pdk, api_key=api_key, model=model
    )
    body = payload["sdc"]
    notes = payload["notes"]
    header = (
        f"# Auto-generated initial SDC for {design_name}\n"
        f"# PDK: {pdk}\n"
        f"# Clocks: {', '.join(c.get('name', '?') for c in clocks)}\n"
        f"# Notes:\n"
        + "".join(f"#   - {n}\n" for n in notes)
        + "#\n"
        f"# REVIEW BEFORE USE — this is a starter file, not a verified constraint set.\n\n"
    )
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(header + body + "\n")
    return out_path
