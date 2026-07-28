"""Explainable telemetry-quality checks."""

from __future__ import annotations

from collections import Counter
from datetime import timedelta

from pydantic import BaseModel, Field

from noc_assurance.models import Scenario, TelemetryStatus


class DataQualityResult(BaseModel):
    score: float = Field(ge=0, le=100)
    status: TelemetryStatus
    missing_intervals: int
    stale_points: int
    duplicate_records: int
    out_of_order_events: int
    impossible_values: int
    change_window_gaps: int
    components: dict[str, float]
    findings: list[str]


def assess_data_quality(scenario: Scenario) -> DataQualityResult:
    all_points = [point for series in scenario.kpis.values() for point in series]
    missing = sum(point.value is None for point in all_points)
    identifiers = [point.evidence_id for point in all_points]
    duplicates = sum(count - 1 for count in Counter(identifiers).values() if count > 1)
    impossible = sum(
        point.value is not None
        and (
            ("rate" in point.metric or "success" in point.metric or "headroom" in point.metric)
            and not 0 <= point.value <= 100
        )
        for point in all_points
    )
    out_of_order = 0
    stale = 0
    change_gaps = sum(point.value is None and point.change_window == "change-window" for point in all_points)
    for series in scenario.kpis.values():
        timestamps = [point.timestamp for point in series]
        out_of_order += sum(second < first for first, second in zip(timestamps, timestamps[1:], strict=False))
        stale += sum(
            second - first > timedelta(minutes=8) for first, second in zip(timestamps, timestamps[1:], strict=False)
        )

    total = max(len(all_points), 1)
    completeness = max(0.0, 40.0 * (1 - missing / total))
    freshness = max(0.0, 20.0 - stale * 4.0)
    validity = max(0.0, 15.0 - impossible * 7.5)
    uniqueness = max(0.0, 10.0 - duplicates * 3.0)
    ordering = max(0.0, 5.0 - out_of_order * 2.5)
    change_coverage = max(0.0, 10.0 - change_gaps * 2.5)
    components = {
        "completeness": round(completeness, 2),
        "freshness": round(freshness, 2),
        "validity": round(validity, 2),
        "uniqueness": round(uniqueness, 2),
        "ordering": round(ordering, 2),
        "change_window_coverage": round(change_coverage, 2),
    }
    score = round(sum(components.values()), 2)
    status = (
        TelemetryStatus.HEALTHY if score >= 95 else TelemetryStatus.DEGRADED if score >= 60 else TelemetryStatus.FAILED
    )
    findings: list[str] = []
    if missing:
        findings.append(f"{missing} missing metric intervals detected")
    if change_gaps:
        findings.append(f"{change_gaps} gaps overlap the change window")
    if not findings:
        findings.append("Telemetry is complete, ordered, fresh, and valid")
    return DataQualityResult(
        score=score,
        status=status,
        missing_intervals=missing,
        stale_points=stale,
        duplicate_records=duplicates,
        out_of_order_events=out_of_order,
        impossible_values=impossible,
        change_window_gaps=change_gaps,
        components=components,
        findings=findings,
    )
