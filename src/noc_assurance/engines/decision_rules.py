"""Deterministic telecom operational decision rules."""

from __future__ import annotations

from noc_assurance.engines.confidence import calculate_confidence
from noc_assurance.engines.correlation import calculate_change_correlation
from noc_assurance.engines.data_quality import assess_data_quality
from noc_assurance.engines.statistics import analyze_kpis
from noc_assurance.models import (
    Action,
    Assessment,
    ChangeCorrelation,
    Scenario,
    ServiceImpact,
    TelemetryStatus,
)


def _service_signals(scenario: Scenario) -> list[str]:
    return [
        item.evidence_id
        for item in scenario.evidence
        if item.kind in {"service_kpi", "synthetic_test", "customer"}
        and (
            item.value is False
            or (isinstance(item.value, (int, float)) and item.signal == "complaints" and item.value > 0)
            or item.signal in {"registration_success_rate", "diameter_timeout_rate"}
        )
    ]


def assess_scenario(scenario: Scenario) -> Assessment:
    quality = assess_data_quality(scenario)
    findings = analyze_kpis(scenario)
    correlation = calculate_change_correlation(scenario, findings)
    service_signal_ids = _service_signals(scenario)
    missing = sorted(set(scenario.mandatory_evidence) - set(scenario.present_evidence))
    healthy_reachability = any(
        evidence.kind == "reachability" and evidence.value is True for evidence in scenario.evidence
    )
    contradictions = ["Healthy node reachability"] if healthy_reachability and len(service_signal_ids) >= 2 else []
    rule_matches: list[str] = []
    blockers: list[str] = []

    if not scenario.security.get("critical_violation", False):
        security_ok = True
    else:
        security_ok = False
        blockers.append("Critical security policy violation")
        rule_matches.append("RULE-GOV-006")

    if scenario.change.planned_topology_change:
        stable_service = any(
            item.signal == "service_success" and isinstance(item.value, (int, float)) and item.value >= 98
            for item in scenario.evidence
        )
        capacity_ok = any(
            item.signal == "headroom" and isinstance(item.value, (int, float)) and item.value >= 30
            for item in scenario.evidence
        )
        no_customers = any(item.signal == "complaints" and item.value == 0 for item in scenario.evidence)
        if stable_service and capacity_ok and no_customers:
            impact = ServiceImpact.EXPECTED_NEW_NORMAL
            action = Action.ACCEPT_NEW_BASELINE
            classification = "Expected Topology-Driven Traffic Redistribution"
            severity = "Observation"
            rule_matches.append("RULE-NRM-005")
        else:
            impact = ServiceImpact.UNCERTAIN
            action = Action.CONTINUE_OBSERVATION
            classification = "Uncertain Topology Change Outcome"
            severity = "Risk"
    elif len(service_signal_ids) >= 2 and correlation.level == ChangeCorrelation.HIGH:
        impact = ServiceImpact.CONFIRMED
        action = Action.INITIATE_APPROVED_ROLLBACK
        classification = "Confirmed Customer-Impacting Service Degradation"
        severity = "Major"
        rule_matches.extend(["RULE-SVC-002", "RULE-RBK-004"])
    elif quality.status != TelemetryStatus.HEALTHY and len(service_signal_ids) < 2:
        impact = ServiceImpact.NONE
        action = Action.CONTINUE_OBSERVATION
        classification = "Observability Degradation — No Confirmed Service Impact"
        severity = "Observation"
        rule_matches.append("RULE-OBS-001")
    else:
        impact = ServiceImpact.UNCERTAIN
        action = Action.CONTINUE_OBSERVATION
        classification = "Uncertain — Additional Evidence Required"
        severity = "Risk"

    if missing:
        rule_matches.append("RULE-CHG-003")
    if (
        len(scenario.present_evidence) / max(len(scenario.mandatory_evidence), 1) < 0.5
        or not service_signal_ids
        and quality.status == TelemetryStatus.HEALTHY
        and not scenario.change.planned_topology_change
    ):
        impact = ServiceImpact.UNCERTAIN
        action = Action.CONTINUE_OBSERVATION
        classification = "Uncertain — Insufficient Independent Evidence"

    if not security_ok:
        action = Action.REJECT_CLOSURE
    confidence = calculate_confidence(
        scenario,
        quality,
        correlation,
        len(service_signal_ids),
        len(contradictions),
    )
    if impact == ServiceImpact.UNCERTAIN and confidence.total > 0.69:
        confidence = confidence.model_copy(update={"total": 0.69})

    evidence_ids = [item.evidence_id for item in scenario.evidence]
    next_steps = {
        Action.INITIATE_APPROVED_ROLLBACK: [
            "Initiate the approved rollback plan after human approval",
            "Declare a simulated Major Incident",
            "Freeze unrelated changes",
            "Escalate to Core, Transport, and Vendor Support",
        ],
        Action.ACCEPT_NEW_BASELINE: [
            "Accept the new operational baseline",
            "Update thresholds after capacity validation",
            "Continue busy-hour capacity observation",
        ],
        Action.CONTINUE_OBSERVATION: [
            "Continue observation",
            "Do not roll back on telemetry loss alone",
            "Open a monitoring-data incident if statistics do not recover",
        ],
        Action.REJECT_CLOSURE: ["Resolve policy blockers before execution or closure"],
    }[action]
    statistical = [
        (
            f"{finding.metric}: median {finding.baseline_median} → {finding.current_median} "
            f"({finding.deviation_percent:+.1f}%), MAD {finding.median_absolute_deviation}"
        )
        for finding in findings.values()
    ]
    return Assessment(
        assessment_id=f"ASM-{scenario.scenario_id}",
        change_id=scenario.change.change_id,
        classification=classification,
        service_impact=impact,
        telemetry_status=quality.status,
        change_correlation=correlation.level,
        severity=severity,
        confidence=confidence.total,
        recommended_action=action,
        evidence_ids=evidence_ids,
        missing_evidence=missing,
        contradictory_evidence=contradictions,
        rule_matches=rule_matches,
        statistical_findings=statistical,
        required_approver="Operations Manager",
        next_steps=next_steps,
        blockers=blockers,
        confidence_breakdown=confidence,
    )
