"""Lightweight flow risk scoring for Librelane runs.

This helper is intentionally dependency-free so it can be imported by scripts,
notebooks, or future CLI commands without touching the main flow engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class FlowMetric:
    name: str
    value: float
    limit: float
    direction: str = "max"
    weight: float = 1.0


def score_flow_risk(metrics: Iterable[FlowMetric]) -> dict[str, object]:
    """Return a deterministic 0-100 risk score from timing/DRC/util metrics.

    ``direction`` is ``"max"`` when values above the limit are risky and
    ``"min"`` when values below the limit are risky, such as setup slack.
    """

    findings: list[dict[str, object]] = []
    weighted_score = 0.0
    total_weight = 0.0

    for metric in metrics:
        scale = max(abs(metric.limit), 1.0)
        if metric.direction == "min":
            ratio = max(0.0, (metric.limit - metric.value) / scale)
        else:
            ratio = max(0.0, (metric.value - metric.limit) / scale)
        contribution = min(100.0, ratio * 100.0) * metric.weight
        weighted_score += contribution
        total_weight += metric.weight
        if ratio > 0:
            findings.append({
                "metric": metric.name,
                "value": metric.value,
                "limit": metric.limit,
                "direction": metric.direction,
                "severity": "critical" if ratio >= 0.5 else "warning",
            })

    score = round(weighted_score / total_weight, 2) if total_weight else 0.0
    status = "green" if score < 10 else "watch" if score < 35 else "red"
    return {
        "score": score,
        "status": status,
        "findings": findings,
        "recommendation": (
            "Flow looks healthy; keep current constraints."
            if status == "green"
            else "Review failing metrics before committing this run as a baseline."
        ),
    }
