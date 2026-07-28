from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.governance import execute_human_decision
from noc_assurance.models import Action, Scenario
from noc_assurance.repositories import StateRepository


def test_no_write_action_without_human_approval(tmp_path: Path, scenario3: Scenario) -> None:
    repository = StateRepository(tmp_path / "state.db")
    result = execute_human_decision(
        repository,
        "session-a",
        scenario3,
        assess_scenario(scenario3),
        "L1 Operator",
        Action.INITIATE_APPROVED_ROLLBACK,
        "Rollback requested from current evidence.",
    )
    assert not result.approved
    assert repository.get_state("session-a") == {}
    assert len(repository.list_audit("session-a")) == 1


def test_approved_decision_updates_state_and_audit(tmp_path: Path, scenario3: Scenario) -> None:
    repository = StateRepository(tmp_path / "state.db")
    result = execute_human_decision(
        repository,
        "session-a",
        scenario3,
        assess_scenario(scenario3),
        "Operations Manager",
        Action.INITIATE_APPROVED_ROLLBACK,
        "Customer impact and two service guardrails justify controlled rollback.",
    )
    assert result.approved
    assert repository.get_state("session-a")["change_status"] == "rollback_authorized_simulation"
    assert len(repository.list_audit("session-a")) == 1


def test_human_rationale_is_required(tmp_path: Path, scenario3: Scenario) -> None:
    repository = StateRepository(tmp_path / "state.db")
    result = execute_human_decision(
        repository,
        "s",
        scenario3,
        assess_scenario(scenario3),
        "Operations Manager",
        Action.INITIATE_APPROVED_ROLLBACK,
        "",
    )
    assert any("Human rationale is required" in item for item in result.blockers)


def test_segregation_of_duties_blocks_action(tmp_path: Path, scenario3: Scenario) -> None:
    scenario = scenario3.model_copy(deep=True)
    scenario.security["segregation_of_duties"] = False
    result = execute_human_decision(
        StateRepository(tmp_path / "state.db"),
        "s",
        scenario,
        assess_scenario(scenario),
        "Operations Manager",
        Action.INITIATE_APPROVED_ROLLBACK,
        "Attempting controlled rollback with evidence.",
    )
    assert not result.approved
    assert any("Segregation" in item for item in result.blockers)


def test_missing_evidence_blocks_closure(tmp_path: Path, scenario1: Scenario) -> None:
    result = execute_human_decision(
        StateRepository(tmp_path / "state.db"),
        "s",
        scenario1,
        assess_scenario(scenario1),
        "Change Approver",
        Action.APPROVE_CLOSURE,
        "Closure requested after assessment.",
    )
    assert not result.approved
    assert any("Mandatory evidence" in item for item in result.blockers)


def test_critical_security_violation_blocks_closure(tmp_path: Path, scenario2: Scenario) -> None:
    scenario = scenario2.model_copy(deep=True)
    scenario.security["critical_violation"] = True
    result = execute_human_decision(
        StateRepository(tmp_path / "state.db"),
        "s",
        scenario,
        assess_scenario(scenario),
        "Change Approver",
        Action.APPROVE_CLOSURE,
        "Closure requested after all operational checks.",
    )
    assert not result.approved
    assert any("security" in item.lower() for item in result.blockers)


def test_audit_is_database_append_only(tmp_path: Path, scenario3: Scenario) -> None:
    repository = StateRepository(tmp_path / "state.db")
    execute_human_decision(
        repository,
        "s",
        scenario3,
        assess_scenario(scenario3),
        "Operations Manager",
        Action.INITIATE_APPROVED_ROLLBACK,
        "Controlled rollback based on customer-impact evidence.",
    )
    with pytest.raises(sqlite3.DatabaseError):
        repository.connection.execute("UPDATE audit_log SET new_state='tampered'")


def test_reset_restores_state_but_preserves_audit(tmp_path: Path, scenario3: Scenario) -> None:
    repository = StateRepository(tmp_path / "state.db")
    execute_human_decision(
        repository,
        "s",
        scenario3,
        assess_scenario(scenario3),
        "Operations Manager",
        Action.INITIATE_APPROVED_ROLLBACK,
        "Controlled rollback based on customer-impact evidence.",
    )
    repository.reset_session("s", "Operations Manager")
    assert repository.get_state("s") == {}
    records = repository.list_audit("s")
    assert records[-1].selected_action == "reset_demo"
