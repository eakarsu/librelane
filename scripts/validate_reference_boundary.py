#!/usr/bin/env python3
"""Validate the fork/reference boundary without importing or running LibreLane."""

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    boundary = json.loads((ROOT / "REFERENCE_BOUNDARY.json").read_text(encoding="utf-8"))
    assert boundary["decision"] == "retain-as-pinned-upstream-fork-reference"
    assert boundary["application_intended"] is False
    assert boundary["upstream"]["repository"] == "https://github.com/librelane/librelane"
    assert boundary["upstream"]["project_version"] == "3.0.2"
    assert boundary["local_fork"]["contains_local_overlay"] is True
    assert boundary["local_fork"]["overlay_status"] == "unsupported-pending-independent-review"
    assert boundary["runtime_support_status"] == "not-operated-or-supported-by-this-local-portfolio"

    commit_pattern = re.compile(r"^[0-9a-f]{40}$")
    assert commit_pattern.fullmatch(boundary["upstream"]["last_identified_upstream_commit"])
    assert commit_pattern.fullmatch(boundary["local_fork"]["reviewed_commit"])
    assert re.fullmatch(r"[0-9a-f]{64}", boundary["local_fork"]["package_manifest_sha256"])

    license_bytes = (ROOT / "License").read_bytes()
    assert hashlib.sha256(license_bytes).hexdigest() == boundary["license"]["license_file_sha256"]
    assert b"Apache License" in license_bytes

    gitmodules = (ROOT / ".gitmodules").read_text(encoding="utf-8")
    for submodule in boundary["submodules"]:
        assert commit_pattern.fullmatch(submodule["commit"])
        assert submodule["path"] in gitmodules
        assert submodule["checkout_present"] is False

    for relative in (
        "PROVENANCE_LOCAL.md",
        "LOCAL_OVERLAY.md",
        "SECURITY_LOCAL.md",
        "Readme.md",
        "pyproject.toml",
        "librelane/__main__.py",
    ):
        assert (ROOT / relative).is_file(), f"missing boundary evidence: {relative}"

    print("LibreLane fork/reference boundary: PASS")


if __name__ == "__main__":
    main()
