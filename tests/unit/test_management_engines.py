from __future__ import annotations

from noc_assurance.engines.automation_value import calculate_automation_value
from noc_assurance.engines.configuration_compliance import assess_configuration
from noc_assurance.engines.patch_readiness import assess_patch_readiness
from noc_assurance.engines.problem_detection import detect_problem_pattern
from noc_assurance.engines.sla_wla import assess_sla_wla


def test_configuration_drift_blocks_closure() -> None:
    result = assess_configuration(
        approved_target="4.3.2",
        observed={"A": "4.3.2", "B": "4.2.9"},
        cmdb_state="All nodes 4.2.9",
    )
    assert result.drift_detected
    assert result.closure_blocked


def test_sla_wla_risk_recommends_escalation() -> None:
    result = assess_sla_wla(elapsed_minutes=167, target_minutes=240, l1_breached=True)
    assert result.remaining_minutes == 73
    assert result.escalation_required


def test_patch_blockers_prevent_ready() -> None:
    result = assess_patch_readiness(False, True, False, False)
    assert result.score == 68
    assert result.decision == "Not Ready"
    assert len(result.blockers) == 4


def test_recurring_incidents_recommend_problem_record() -> None:
    result = detect_problem_pattern(14, 41, 38, "Recurring signature")
    assert result.problem_record_recommended
    assert result.priority == "Priority 2"


def test_automation_value_uses_operational_units() -> None:
    result = calculate_automation_value(420, 45, 70)
    assert result.manual_engineer_hours == 315
    assert result.engineer_hours_released == 220.5
