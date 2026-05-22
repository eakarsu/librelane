# Audit Note — librelane

**Date**: 2026-05-06
**Bucket**: A. DETECTOR_FALSE_POSITIVE

## Summary

The audit detector reported this project as missing LLM/AI integration. However,
the whole-project LLM scan returned multiple genuine hits, indicating the detector
was a false positive: the project already has a dedicated AI subpackage with
multiple LLM-powered modules.

## Files containing LLM references

The following files contain real LLM integration code (OpenAI/Anthropic/Claude
or chat/completions API usage):

- `librelane/__main__.py`
- `librelane/ai/__init__.py`
- `librelane/ai/_common.py`
- `librelane/ai/sdc_assistant.py`
- `librelane/ai/drc_explainer.py`
- `librelane/ai/config_optimizer.py`
- `librelane/ai/timing_assistant.py` (additional module visible in directory listing)

These modules cover SDC assistance, DRC explanation, config optimization, and
timing assistance — domain-specific VLSI/EDA AI features that show the project
already has a coherent AI surface.

## Disposition

- Marked as **detector false positive**.
- **No code changes** applied in this batch.
- Existing AI subpackage already covers domain-relevant AI features per the
  audit batch report (batch_10.md → entry #25).

## Audit recommendations applied this batch

**None — by design.** Per `_AUDIT/reports/batch_10.md`, every audit
suggestion for this project requires either a new web surface, a
distributed-execution backend, or an ML place-and-route layer — all of
which are out of scope for an apply batch:

- A web dashboard for VLSI flow management would mean a brand new
  frontend stack (forbidden in this batch).
- A distributed/cloud job-execution surface would require a job
  orchestrator + new infra (NEEDS-PRODUCT-DECISION + NEEDS-CREDS).
- An ML place-and-route layer is a research-grade workstream
  (TOO-RISKY).

The existing AI subpackage (`librelane/ai/_common.py` + four
domain-specific modules) is already well-architected with:
- Backend choice (`openrouter` | `ollama`) for air-gapped chip design.
- Filesystem cache under `~/.librelane/drc_cache/` keyed by content hash.
- 20/hr in-process token-bucket rate limiter.
- 3-strategy JSON parser.
- Default model `anthropic/claude-3-5-sonnet-20241022` (env-overridable).

Adding endpoints / wrapper layers without a corresponding product brief
would be premature.

## Backlog (deferred, prioritised)

1. **Persistent DRC cache hit-rate telemetry** — the on-disk cache exists
   but there is no aggregator; a small CLI `librelane ai cache-stats`
   would close the loop. Self-contained; low risk.
2. **Backend health probe** — `librelane ai ping` that hits the configured
   backend with a tiny prompt and reports model + latency; useful for
   air-gapped deployments to verify Ollama connectivity.
3. **Wrap CLI in optional FastAPI surface** — only after the project
   owner confirms a web surface is desired (NEEDS-PRODUCT-DECISION).
4. **ML-assisted P&R layer** — TOO-RISKY for any apply batch; tracked
   here for completeness.
5. **Distributed/cloud job execution** — needs orchestrator decision
   (Kubernetes? Argo? Slurm?) — NEEDS-PRODUCT-DECISION.

## Files touched this batch

None.

## Apply pass 3 (frontend)

SKIPPED-NO-DOMAIN. librelane is a Python CLI/library for VLSI/EDA flows with no HTTP backend and no frontend by design. AI features live in `librelane/ai/*.py` and are invoked from the CLI. Adding a web UI would require a brand-new web surface (FastAPI + JS app) which is explicitly out of scope per this note's earlier disposition. See `_AUDIT/apply3_logs/ab3_75.md`.

## Apply pass 4 (mechanical backlog)

SKIPPED-NO-DOMAIN. Apply pass 4's mechanical-backlog template is "BE endpoint (with 503-on-no-key) + FE page/tab in an AI Center with JWT bearer". librelane has neither a BE web surface nor a frontend (it is a Python CLI/library for VLSI flows). The remaining mechanical-class backlog items in this note (`librelane ai cache-stats`, `librelane ai ping`) are Python CLI subcommands, not web endpoints, so they fall outside this pass's pattern; logging here for tracking. NEEDS-PRODUCT-DECISION items (FastAPI surface, distributed job execution) and TOO-RISKY items (ML P&R) remain deferred. No code changes this pass.
