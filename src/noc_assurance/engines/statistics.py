"""Interpretable change-window KPI analytics."""

from __future__ import annotations

import statistics
from typing import cast

from pydantic import BaseModel

from noc_assurance.models import KpiPoint, Scenario


class StatisticalFinding(BaseModel):
    metric: str
    baseline_median: float
    current_median: float
    median_absolute_deviation: float
    deviation_percent: float
    guardrail_breached: bool
    direction: str
    evidence_ids: list[str]


def _median(values: list[float]) -> float:
    return float(statistics.median(values)) if values else 0.0


def _is_lower_bad(metric: str) -> bool:
    return any(word in metric for word in ("success", "headroom", "reachability", "completeness"))


def analyze_series(points: list[KpiPoint]) -> StatisticalFinding:
    pre = [point.value for point in points if point.change_window == "pre-change" and point.value is not None]
    post_points = [point for point in points if point.change_window == "post-change" and point.value is not None]
    post = [cast(float, point.value) for point in post_points]
    baseline = _median(pre)
    current = _median(post)
    deviations = [abs(value - baseline) for value in pre]
    mad = _median(deviations)
    percent = ((current - baseline) / baseline * 100) if baseline else (100.0 if current else 0.0)
    thresholds = [point.threshold for point in post_points if point.threshold is not None]
    threshold = thresholds[-1] if thresholds else None
    lower_bad = _is_lower_bad(points[0].metric)
    breached = bool(threshold is not None and (current < threshold if lower_bad else current > threshold))
    direction = "stable" if abs(percent) < 2 else "increased" if percent > 0 else "decreased"
    evidence_ids = [point.evidence_id for point in post_points[-3:]]
    return StatisticalFinding(
        metric=points[0].metric,
        baseline_median=round(baseline, 2),
        current_median=round(current, 2),
        median_absolute_deviation=round(mad, 3),
        deviation_percent=round(percent, 2),
        guardrail_breached=breached,
        direction=direction,
        evidence_ids=evidence_ids,
    )


def analyze_kpis(scenario: Scenario) -> dict[str, StatisticalFinding]:
    return {name: analyze_series(points) for name, points in scenario.kpis.items()}
