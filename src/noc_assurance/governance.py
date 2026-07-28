"""Human approval, policy validation, and auditable simulated transitions."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from pydantic import BaseModel

from noc_assurance.engines.configuration_compliance import assess_configuration
from noc_assurance.models import Action, Assessment, AuditRecord, Scenario
from noc_assurance.repositories import StateRepository


class DecisionOutcome(BaseModel):
    approved: bool
    approval_status: str
    blockers: list[str]
    previous_state: dict[str, str]
    new_state: dict[str, str]
    audit_sequence: int


ACTION_ROLES: dict[Action, set[str]] = {
    Action.INITIATE_APPROVED_ROLLBACK: {"Operations Manager", "Change Approver"},
    Action.APPROVE_CLOSURE: {"Change Approver"},
    Action.DECLARE_MAJOR_INCIDENT: {"Incident Commander", "Operations Manager"},
    Action.ESCALATE: {
        "L2 Engineer",
        "Incident Commander",
        "Operations Manager",
        "Vendor Manager",
    },
    Action.CONTINUE_OBSERVATION: {
        "L1 Operator",
        "L2 Engineer",
        "Incident Commander",
        "Operations Manager",
    },
    Action.ACCEPT_NEW_BASELINE: {"Operations Manager", "Change Approver"},
    Action.REJECT_CLOSURE: {"L2 Engineer", "Operations Manager", "Change Approver"},
}


def _validate(
    scenario: Scenario,
    assessment: Assessment,
    role: str,
    action: Action,
    rationale: str,
) -> list[str]:
    blockers: list[str] = []
    if len(rationale.strip()) < 12:
        blockers.append("Human rationale is required and must be meaningful")
    if role not in ACTION_ROLES[action]:
        blockers.append(f"{role} is not authorized for {action.value}")
    if not scenario.security.get("segregation_of_duties", False):
        blockers.append("Segregation of duties is not satisfied")
    if scenario.security.get("critical_violation", False):
        blockers.append("Critical security policy violation")
    if action == Action.INITIATE_APPROVED_ROLLBACK:
        if not scenario.change.rollback_plan_validated:
            blockers.append("Rollback plan is not validated")
        if role == scenario.change.requester_role:
            blockers.append("Requester cannot approve their own high-risk action")
    if action == Action.APPROVE_CLOSURE:
        if assessment.missing_evidence:
            blockers.append("Mandatory evidence is missing")
        configuration = assess_configuration(
            str(scenario.configuration["approved_target"]),
            dict(scenario.configuration["observed"]),
            str(scenario.configuration["cmdb_state"]),
        )
        if configuration.closure_blocked:
            blockers.append("Configuration drift or CMDB mismatch is unresolved")
    return blockers


def execute_human_decision(
    repository: StateRepository,
    session_id: str,
    scenario: Scenario,
    assessment: Assessment,
    role: str,
    action: Action,
    rationale: str,
) -> DecisionOutcome:
    previous = repository.get_state(session_id)
    blockers = _validate(scenario, assessment, role, action, rationale)
    approved = not blockers
    new_state: dict[str, str] = dict(previous)
    if approved:
        transitions = {
            Action.INITIATE_APPROVED_ROLLBACK: {
                "change_status": "rollback_authorized_simulation",
                "network_action": "none",
            },
            Action.DECLARE_MAJOR_INCIDENT: {"incident_status": "major_incident_declared_simulation"},
            Action.APPROVE_CLOSURE: {"change_status": "closure_approved_simulation"},
            Action.CONTINUE_OBSERVATION: {"change_status": "observation"},
            Action.ACCEPT_NEW_BASELINE: {"change_status": "new_baseline_pending_validation"},
            Action.ESCALATE: {"escalation_status": "simulated_escalation_recorded"},
            Action.REJECT_CLOSURE: {"change_status": "closure_rejected"},
        }
        new_state.update(transitions[action])
        repository.set_state(session_id, new_state)
    record = AuditRecord(
        timestamp=datetime.now(UTC),
        session_id=session_id,
        user_role=role,
        selected_action=action.value,
        human_rationale=rationale or "No rationale supplied; decision blocked.",
        evidence_ids=assessment.evidence_ids,
        previous_state=json.dumps(previous, sort_keys=True),
        new_state=json.dumps(new_state if approved else previous, sort_keys=True),
        required_approval=assessment.required_approver,
        approval_status="Approved" if approved else "Blocked",
        rule_checks=assessment.rule_matches,
        policy_blockers=blockers,
        ai_recommendation=assessment.recommended_action.value,
    )
    sequence = repository.append_audit(record)
    return DecisionOutcome(
        approved=approved,
        approval_status=record.approval_status,
        blockers=blockers,
        previous_state=previous,
        new_state=new_state if approved else previous,
        audit_sequence=sequence,
    )
