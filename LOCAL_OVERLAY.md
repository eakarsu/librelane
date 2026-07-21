# Local overlay boundary

The following paths differ from the identified upstream baseline
`276a5c82b881a243b2b9654c08708bb0876918eb`:

- `.gitignore`
- `_AUDIT_NOTE.md`
- `codex-custom-viz-and-ops.html`
- `insights-timeline-view.html`
- `librelane/__main__.py`
- `librelane/ai/`
- `librelane/flow_risk.py`
- `pyproject.toml`

They are local fork modifications, not upstream LibreLane release evidence.
The HTML files are static audit artifacts, not product frontends. The AI
modules can transmit configuration, timing, DRC, or constraint content to a
configured remote model. They must not be used with confidential design or PDK
data, production credentials, or unrestricted model output. No correctness
claim is made for AI-generated SDC, configuration, timing, physical-design, or
risk advice.

Before enabling the overlay, assign an owner and complete deterministic output
schemas, adversarial prompt/data tests, provider egress controls, privacy and
retention review, cost/rate limits, offline failure behavior, chip-domain expert
acceptance, and full upstream regression/EDA tests. Until then, use this tree
only as a source/reference inventory; prefer a clean, verified upstream release
for actual LibreLane work.

If a portfolio application is desired, build it behind a separate product
boundary. It must define its own users and workflow, configuration/secrets
contract, job isolation, artifact storage, PDK/tool licensing, permissions,
tests, release process, security owner, and support policy. This reference fork
does not supply that product boundary.
