# Local provenance and retention decision

This directory is retained as a **pinned upstream fork/reference** for the
LibreLane ASIC-flow infrastructure. It is not an original portfolio
application, hosted service, or independently supported chip-design product.

## Upstream layer

- Upstream project: `https://github.com/librelane/librelane`
- Declared package version: `3.0.2`
- Last commit in this history identified as upstream work:
  `276a5c82b881a243b2b9654c08708bb0876918eb`
- Upstream maintainers are the two maintainers declared in `pyproject.toml`.
- Upstream entry point is the `librelane` Python CLI/library, whose full EDA
  operation requires separately provisioned tools, PDKs, and design inputs.

The configured Git remote points to the local custodian's fork
(`eakarsu/librelane`), not to the upstream project. Add a separate `upstream`
remote only during a deliberate update review; do not silently rebase or merge.

## Local overlay

Three local commits after the identified upstream baseline add 1,373 lines
across audit notes/visualizations, `librelane/flow_risk.py`, and a locally
authored `librelane/ai/` CLI overlay, with changes to `librelane/__main__.py`
and `pyproject.toml`. These changes are not represented as upstream LibreLane
features. The overlay is unsupported pending independent functional, privacy,
security, licensing, prompt-injection, cost, and chip-design validation.
See `LOCAL_OVERLAY.md` for the exact boundary.

The reviewed local commit is
`504a4aa4ad1c68a6f52a8188b39da090de95ac01`. The recorded package-manifest
digest covers the 219 regular tracked files under `pyproject.toml`,
`poetry.lock`, `librelane/`, and `test/`. Gitlink directories are deliberately
excluded from that digest and recorded separately in `REFERENCE_BOUNDARY.json`.

## License

The checked-in `License` is Apache License 2.0 and has SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
The upstream readme states that Nix files are MIT licensed. Preserve the
license, notices, authorship, trademark statements, file-level SPDX markers,
and upstream history when copying or updating material. This inventory is not
legal advice; a product extraction still requires license review of the exact
files, PDK, EDA tools, models, and generated artifacts involved.

## Update strategy

1. Fetch upstream into a distinct remote and identify a signed/released commit.
2. Review the upstream diff, changelog, security notices, dependency lock, Nix
   inputs, submodule pins, and license changes before merging.
3. Rebase or reimplement the local overlay explicitly; never describe it as
   upstream functionality.
4. Run upstream CI in an isolated EDA environment and independently test every
   retained overlay feature with non-confidential designs.
5. Update the pinned commits, manifest digest, risk record, and this document
   only after review. Archive the fork if no custodian accepts this duty.
