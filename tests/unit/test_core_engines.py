from __future__ import annotations

from copy import deepcopy

from noc_assurance.engines.correlation import calculate_change_correlation
from noc_assurance.engines.data_quality import assess_data_quality
from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.engines.statistics import analyze_kpis
from noc_assurance.models import Action, ChangeCorrelation, Scenario, ServiceImpact


def test_missing_statistics_do_not_trigger_rollback(scenario1: Scenario) -> None:
    result = assess_scenario(scenario1)
    assert result.recommended_action == Action.CONTINUE_OBSERVATION
    assert result.service_impact == ServiceImpact.NONE


def test_healthy_reachability_does_not_override_degraded_service(scenario3: Scenario) -> None:
    result = assess_scenario(scenario3)
    assert result.service_impact == ServiceImpact.CONFIRMED
    assert result.recommended_action == Action.INITIATE_APPROVED_ROLLBACK


def test_expected_redistribution_is_new_normal(scenario2: Scenario) -> None:
    result = assess_scenario(scenario2)
    assert result.service_impact == ServiceImpact.EXPECTED_NEW_NORMAL
    assert result.recommended_action == Action.ACCEPT_NEW_BASELINE


def test_customer_impact_triggers_incident_escalation(scenario3: Scenario) -> None:
    result = assess_scenario(scenario3)
    assert "Declare a simulated Major Incident" in result.next_steps


def test_recommendation_contains_evidence_ids(scenario3: Scenario) -> None:
    assert assess_scenario(scenario3).evidence_ids


def test_missing_evidence_can_produce_uncertain(scenario3: Scenario) -> None:
    scenario = scenario3.model_copy(deep=True)
    scenario.present_evidence = ["precheck"]
    scenario.evidence = scenario.evidence[:1]
    result = assess_scenario(scenario)
    assert result.service_impact == ServiceImpact.UNCERTAIN
    assert result.recommended_action != Action.INITIATE_APPROVED_ROLLBACK


def test_data_quality_is_calculated(scenario1: Scenario) -> None:
    result = assess_data_quality(scenario1)
    assert 0 < result.score < 100
    assert result.missing_intervals == 2
    assert sum(result.components.values()) == result.score


def test_statistical_findings_are_interpretable(scenario3: Scenario) -> None:
    findings = analyze_kpis(scenario3)
    registration = findings["Registration Success"]
    assert registration.deviation_percent < -10
    assert registration.guardrail_breached
    assert registration.median_absolute_deviation >= 0


def test_change_correlation_uses_time_topology_and_kpi(scenario3: Scenario) -> None:
    result = calculate_change_correlation(scenario3, analyze_kpis(scenario3))
    assert result.level == ChangeCorrelation.HIGH
    assert result.temporal_score > 0
    assert result.topology_score == 1


def test_synthetic_data_is_reproducible(scenario3: Scenario) -> None:
    clone = deepcopy(scenario3)
    from noc_assurance.synthetic import get_scenario

    assert clone == get_scenario("SCN-003")
