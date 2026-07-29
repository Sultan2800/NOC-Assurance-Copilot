"""Synthetic read-adapter contracts and scenario-backed demonstration records."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from noc_assurance.models import Scenario


@dataclass(frozen=True)
class SourceSnapshot:
    """One explicitly synthetic integration-source snapshot."""

    source_id: str
    source_name: str
    domain: str
    reference: str
    connection_status: str
    contract_status: str
    data_state: str
    freshness: str
    simulated_record_count: int
    records: tuple[dict[str, str], ...]
    synthetic: bool = True

    def summary_row(self) -> dict[str, str | int]:
        return {
            "source": self.source_name,
            "domain": self.domain,
            "connection": self.connection_status,
            "contract": self.contract_status,
            "data_state": self.data_state,
            "freshness": self.freshness,
            "synthetic_records": self.simulated_record_count,
            "mode": "Synthetic",
        }


class ReadAdapter(Protocol):
    synthetic: bool

    def fetch(self, reference: str, scenario: Scenario) -> SourceSnapshot: ...


SOURCE_DEFINITIONS = {
    "network_management": ("Network Management / OSS", "Resources and topology"),
    "performance_management": ("Performance Management", "KPIs and telemetry"),
    "alarm_management": ("Alarm Management", "Events and alarms"),
    "log_management": ("Log Management", "Diagnostic logs"),
    "ticketing": ("Ticketing", "Change, incident, and problem"),
    "cmdb": ("CMDB", "Configuration and service mapping"),
    "vendor_cases": ("Vendor Cases", "Supplier escalation"),
    "identity_approvals": ("Identity & Approvals", "Roles and governed approval"),
}


def _string(value: object) -> str:
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if value is None:
        return "Not collected"
    return str(value)


def _network_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    reachability = next(
        (item.value for item in scenario.evidence if item.kind == "reachability" and item.signal == "nodes_reachable"),
        None,
    )
    records: list[dict[str, str]] = []
    for index, resource in enumerate(scenario.resources):
        if scenario.change.planned_topology_change and index == 0:
            operational_state = "Planned isolation"
        elif reachability is True:
            operational_state = "Reachable"
        else:
            operational_state = "Observed"
        records.append(
            {
                "resource_id": resource,
                "administrative_state": "Unlocked",
                "operational_state": operational_state,
                "service_context": ", ".join(scenario.services),
                "change_id": scenario.change.change_id,
                "source_mode": "Synthetic",
            }
        )
    return tuple(records)


def _performance_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    records: list[dict[str, str]] = []
    for display_name, points in scenario.kpis.items():
        latest = points[-1]
        records.append(
            {
                "metric": display_name,
                "current": f"{_string(latest.value)} {latest.unit}".strip(),
                "baseline": f"{latest.baseline} {latest.unit}".strip(),
                "guardrail": (
                    f"{latest.threshold} {latest.unit}".strip() if latest.threshold is not None else "Context only"
                ),
                "state": latest.interpretation,
                "evidence_id": latest.evidence_id,
                "source_mode": "Synthetic",
            }
        )
    return tuple(records)


def _alarm_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    return tuple(
        {
            "alarm_id": _string(alarm.get("id")),
            "severity": _string(alarm.get("severity")),
            "condition": _string(alarm.get("text")),
            "resource": scenario.resources[index % len(scenario.resources)],
            "change_id": scenario.change.change_id,
            "source_mode": "Synthetic",
        }
        for index, alarm in enumerate(scenario.alarms)
    )


def _log_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    return tuple(
        {
            "log_id": _string(log.get("id")),
            "level": _string(log.get("level")),
            "message": _string(log.get("text")),
            "resource": scenario.resources[index % len(scenario.resources)],
            "correlation_reference": scenario.change.change_id,
            "source_mode": "Synthetic",
        }
        for index, log in enumerate(scenario.logs)
    )


def _ticket_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    incident = scenario.incident
    problem = scenario.problem
    return (
        {
            "record_id": scenario.change.change_id,
            "record_type": "Change",
            "priority": scenario.change.risk_level,
            "status": scenario.change.implementation_status,
            "owner": scenario.change.requester_role,
            "source_mode": "Synthetic",
        },
        {
            "record_id": _string(incident.get("incident_id")),
            "record_type": "Incident",
            "priority": _string(incident.get("severity")),
            "status": _string(incident.get("status")),
            "owner": _string(incident.get("incident_commander")),
            "source_mode": "Synthetic",
        },
        {
            "record_id": "PRB-SYN-014",
            "record_type": "Problem",
            "priority": _string(problem.get("priority")),
            "status": "Open",
            "owner": _string(problem.get("corrective_owner")),
            "source_mode": "Synthetic",
        },
    )


def _cmdb_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    target = _string(scenario.configuration.get("approved_target"))
    observed = dict(scenario.configuration.get("observed", {}))
    services = ", ".join(scenario.services)
    return tuple(
        {
            "configuration_item": _string(resource),
            "observed_version": _string(version),
            "approved_target": target,
            "reconciliation": "Aligned" if _string(version) == target else "Drift detected",
            "service_relationship": services,
            "source_mode": "Synthetic",
        }
        for resource, version in observed.items()
    )


def _vendor_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    timers = scenario.sla_wla
    engaged = bool(timers.get("vendor_engaged"))
    return (
        {
            "case_id": f"VND-SYN-{scenario.scenario_id[-3:]}",
            "trigger": _string(scenario.incident.get("severity")) if engaged else "No active trigger",
            "status": _string(timers.get("vendor_status")),
            "response_wla": "60 min",
            "next_escalation": _string(scenario.incident.get("next_escalation")),
            "source_mode": "Synthetic",
        },
    )


def _identity_records(scenario: Scenario) -> tuple[dict[str, str], ...]:
    return (
        {
            "role": "L2 Engineer",
            "governed_capability": "Submit evidence and propose action",
            "approval_scope": "No high-risk self-approval",
            "segregation_control": "Enforced",
            "source_mode": "Synthetic",
        },
        {
            "role": "Operations Manager",
            "governed_capability": "Approve controlled rollback",
            "approval_scope": scenario.change.domain,
            "segregation_control": "Enforced",
            "source_mode": "Synthetic",
        },
        {
            "role": "Change Approver",
            "governed_capability": "Validate change and closure",
            "approval_scope": scenario.change.change_id,
            "segregation_control": "Enforced",
            "source_mode": "Synthetic",
        },
        {
            "role": "Vendor Manager",
            "governed_capability": "Coordinate supplier escalation",
            "approval_scope": "Vendor case only",
            "segregation_control": "Enforced",
            "source_mode": "Synthetic",
        },
    )


def _records(source_id: str, scenario: Scenario) -> tuple[dict[str, str], ...]:
    builders = {
        "network_management": _network_records,
        "performance_management": _performance_records,
        "alarm_management": _alarm_records,
        "log_management": _log_records,
        "ticketing": _ticket_records,
        "cmdb": _cmdb_records,
        "vendor_cases": _vendor_records,
        "identity_approvals": _identity_records,
    }
    return builders[source_id](scenario)


def _data_state(source_id: str, scenario: Scenario) -> str:
    if source_id == "performance_management":
        missing = any(point.value is None for points in scenario.kpis.values() for point in points)
        breached = any(
            point.interpretation == "Guardrail breached" for points in scenario.kpis.values() for point in points[-10:]
        )
        if missing:
            return "Telemetry gap simulated"
        if breached:
            return "Guardrail breach simulated"
        return "Within expected range"
    if source_id == "alarm_management":
        severities = {str(item.get("severity", "")).lower() for item in scenario.alarms}
        return "Critical evidence simulated" if "critical" in severities else "No critical evidence"
    if source_id == "log_management":
        levels = {str(item.get("level", "")).lower() for item in scenario.logs}
        return "Errors simulated" if "error" in levels else "Informational records"
    if source_id == "ticketing":
        return "Active incident simulated" if bool(scenario.incident.get("declared")) else "No active incident"
    if source_id == "cmdb":
        target = _string(scenario.configuration.get("approved_target"))
        observed = dict(scenario.configuration.get("observed", {}))
        return "Drift simulated" if any(_string(value) != target for value in observed.values()) else "Aligned"
    if source_id == "vendor_cases":
        return "Response pending simulated" if bool(scenario.sla_wla.get("vendor_engaged")) else "Not engaged"
    if source_id == "identity_approvals":
        return "Approval controls defined"
    if scenario.change.planned_topology_change:
        return "Planned topology state"
    if bool(scenario.incident.get("declared")):
        return "Reachable with service impact"
    return "Resources reachable"


def _freshness(source_id: str, scenario: Scenario) -> str:
    if source_id == "performance_management" and any(
        point.value is None for points in scenario.kpis.values() for point in points
    ):
        return "8 min simulated lag"
    return {
        "network_management": "<1 min simulated",
        "performance_management": "5 min simulated",
        "alarm_management": "<1 min simulated",
        "log_management": "<1 min simulated",
        "ticketing": "1 min simulated",
        "cmdb": "5 min simulated",
        "vendor_cases": "15 min simulated",
        "identity_approvals": "Session simulated",
    }[source_id]


class SyntheticAdapter:
    synthetic = True

    def __init__(self, source_id: str, source_name: str, domain: str) -> None:
        self.source_id = source_id
        self.source_name = source_name
        self.domain = domain

    def fetch(self, reference: str, scenario: Scenario) -> SourceSnapshot:
        records = _records(self.source_id, scenario)
        simulated_count = (
            sum(len(points) for points in scenario.kpis.values())
            if self.source_id == "performance_management"
            else len(records)
        )
        return SourceSnapshot(
            source_id=self.source_id,
            source_name=self.source_name,
            domain=self.domain,
            reference=reference,
            connection_status="Not connected",
            contract_status="Read contract defined",
            data_state=_data_state(self.source_id, scenario),
            freshness=_freshness(self.source_id, scenario),
            simulated_record_count=simulated_count,
            records=records,
        )


ADAPTERS: dict[str, SyntheticAdapter] = {
    source_id: SyntheticAdapter(source_id, source_name, domain)
    for source_id, (source_name, domain) in SOURCE_DEFINITIONS.items()
}


def fetch_integration_snapshots(scenario: Scenario) -> tuple[SourceSnapshot, ...]:
    """Return deterministic source snapshots in display order."""
    return tuple(adapter.fetch(scenario.scenario_id, scenario) for adapter in ADAPTERS.values())
