# Copyright 2025-2026 LibreLane Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
"""
LibreLane AI module
-------------------

Optional AI-powered helpers for the LibreLane EDA flow.

Backends supported (selected via ``LIBRELANE_AI_BACKEND``):
- ``openrouter`` (default) — requires ``OPENROUTER_API_KEY``
- ``ollama``               — local inference via ``OLLAMA_URL``
                              (default ``http://localhost:11434/api/chat``)
                              for air-gapped chip design.

Default model is ``anthropic/claude-3-5-sonnet-20241022`` and may be
overridden with ``LIBRELANE_AI_MODEL``.

.. code-block:: python

    from librelane.ai import (
        explain_drc_violation,
        suggest_timing_fixes,
        optimize_flow_config,
        write_optimized_config_with_diff,
        closed_loop_optimize,
        generate_initial_sdc,
        write_initial_sdc,
    )
"""

from ._common import DEFAULT_MODEL, BACKEND, call_llm, parse_ai_json
from .drc_explainer import explain_drc_violation
from .timing_assistant import suggest_timing_fixes
from .config_optimizer import (
    optimize_flow_config,
    write_optimized_config_with_diff,
    closed_loop_optimize,
)
from .sdc_assistant import generate_initial_sdc, write_initial_sdc

__all__ = [
    "DEFAULT_MODEL",
    "BACKEND",
    "call_llm",
    "parse_ai_json",
    "explain_drc_violation",
    "suggest_timing_fixes",
    "optimize_flow_config",
    "write_optimized_config_with_diff",
    "closed_loop_optimize",
    "generate_initial_sdc",
    "write_initial_sdc",
]
