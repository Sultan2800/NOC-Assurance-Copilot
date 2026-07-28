"""Calculated assessment confidence; language models cannot supply this value."""

from __future__ import annotations

from noc_assurance.engines.correlation import CorrelationResult
from noc_assurance.engines.data_quality import DataQualityResult
from noc_assurance.models import ConfidenceBreakdown, Scenario


def calculate_confidence(
    scenario: Scenario,
    data_quality: DataQualityResult,
    correlation: CorrelationResult,
    independent_signal_count: int,
    contradictory_count: int,
    analytics_rules_agree: bool = True,
) -> ConfidenceBreakdown:
    mandatory = max(len(scenario.mandatory_evidence), 1)
    completeness = min(1.0, len(set(scenario.present_evidence)) / mandatory)
    signals = min(1.0, independent_signal_count / 4)
    agreement = 1.0 if analytics_rules_agree else 0.4
    resource_match = correlation.topology_score
    temporal = correlation.temporal_score
    quality = data_quality.score / 100
    customer = 1.0 if any(item.kind == "customer" for item in scenario.evidence) else 0.4
    topology = correlation.topology_score
    penalty = min(0.35, contradictory_count * 0.08)
    weighted = (
        completeness * 0.20
        + signals * 0.15
        + agreement * 0.15
        + resource_match * 0.10
        + temporal * 0.10
        + quality * 0.15
        + customer * 0.10
        + topology * 0.05
        - penalty
    )
    return ConfidenceBreakdown(
        evidence_completeness=round(completeness, 3),
        independent_signals=round(signals, 3),
        analytics_rule_agreement=round(agreement, 3),
        resource_match=round(resource_match, 3),
        temporal_proximity=round(temporal, 3),
        data_quality=round(quality, 3),
        customer_signal=round(customer, 3),
        topology_consistency=round(topology, 3),
        contradiction_penalty=round(penalty, 3),
        total=round(max(0.0, min(1.0, weighted)), 3),
    )
