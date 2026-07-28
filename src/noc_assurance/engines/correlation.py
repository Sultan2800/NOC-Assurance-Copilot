"""Transparent temporal, topology, and KPI correlation."""

from __future__ import annotations

from pydantic import BaseModel, Field

from noc_assurance.engines.statistics import StatisticalFinding
from noc_assurance.models import ChangeCorrelation, Scenario


class CorrelationResult(BaseModel):
    score: float = Field(ge=0, le=1)
    level: ChangeCorrelation
    temporal_score: float
    topology_score: float
    kpi_score: float
    explanation: list[str]


def calculate_change_correlation(
    scenario: Scenario,
    findings: dict[str, StatisticalFinding],
) -> CorrelationResult:
    relevant = [
        finding
        for finding in findings.values()
        if finding.guardrail_breached and finding.metric != "customer_complaints"
    ]
    topology_match = any(
        evidence.signal == "resource_scope_match" and evidence.value is True for evidence in scenario.evidence
    )
    if scenario.change.planned_topology_change:
        topology_match = True

    temporal = 1.0 if relevant else 0.25
    topology = 1.0 if topology_match else 0.5
    kpi = min(1.0, len(relevant) / 2)
    score = round(0.35 * temporal + 0.30 * topology + 0.35 * kpi, 2)
    level = (
        ChangeCorrelation.HIGH
        if score >= 0.75
        else ChangeCorrelation.MEDIUM
        if score >= 0.45
        else ChangeCorrelation.LOW
    )
    explanation = [
        f"Temporal proximity contribution: {temporal:.2f}",
        f"Affected topology match contribution: {topology:.2f}",
        f"Relevant KPI deviation contribution: {kpi:.2f}",
    ]
    return CorrelationResult(
        score=score,
        level=level,
        temporal_score=temporal,
        topology_score=topology,
        kpi_score=kpi,
        explanation=explanation,
    )
