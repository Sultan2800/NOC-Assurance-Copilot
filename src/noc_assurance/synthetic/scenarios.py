"""Complete, deterministic synthetic telecom assurance scenarios."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

from noc_assurance.models import Action, Change, Evidence, KpiPoint, Scenario

SEED = 20260730
BASE_TIME = datetime(2026, 7, 28, 9, 0, tzinfo=UTC)


def _series(
    metric: str,
    before: float,
    after: float,
    threshold: float | None,
    unit: str,
    prefix: str,
    *,
    missing: range | None = None,
    seed_offset: int = 0,
) -> list[KpiPoint]:
    rng = np.random.default_rng(SEED + seed_offset)
    points: list[KpiPoint] = []
    for index in range(24):
        value = before if index < 12 else after
        observed: float | None = float(value + rng.normal(0, max(abs(value) * 0.003, 0.01)))
        if missing and index in missing:
            observed = None
        position = "pre-change" if index < 10 else "change-window" if index < 14 else "post-change"
        risky = (
            observed is not None
            and threshold is not None
            and (observed < threshold if "success" in metric or "headroom" in metric else observed > threshold)
        )
        points.append(
            KpiPoint(
                timestamp=BASE_TIME + timedelta(minutes=5 * index),
                metric=metric,
                value=round(observed, 2) if observed is not None else None,
                baseline=before,
                threshold=threshold,
                unit=unit,
                evidence_id=f"{prefix}-{index + 1:03}",
                change_window=position,
                interpretation="Guardrail breached" if risky else "Within expected range",
            )
        )
    return points


def _incident(
    change_id: str,
    *,
    severity: str,
    status: str,
    declared: bool,
    mttd_minutes: int,
    mtta_minutes: int,
    current_mttr_minutes: int,
    incident_commander: str,
    workstreams: list[str],
    workaround: str,
    communication_cadence: str,
    restoration_status: str,
    next_escalation: str,
) -> dict[str, Any]:
    """One incident record whose posture matches its own scenario."""
    return {
        "incident_id": f"INC-{change_id[-3:]}",
        "severity": severity,
        "status": status,
        "declared": declared,
        "affected_regions": ["Synthetic Central Region"],
        "detection_time": "09:42 UTC",
        "mttd_minutes": mttd_minutes,
        "mtta_minutes": mtta_minutes,
        "current_mttr_minutes": current_mttr_minutes,
        "incident_commander": incident_commander,
        "workstreams": workstreams,
        "workaround": workaround,
        "communication_cadence": communication_cadence,
        "restoration_status": restoration_status,
        "next_escalation": next_escalation,
    }


def _sla_wla(
    *,
    elapsed_minutes: int,
    l1_breached: bool,
    l1_status: str,
    l2_status: str,
    vendor_status: str,
    vendor_engaged: bool,
) -> dict[str, Any]:
    target_minutes = 240
    return {
        "customer_target_minutes": target_minutes,
        "elapsed_minutes": elapsed_minutes,
        "remaining_minutes": max(0, target_minutes - elapsed_minutes),
        "l1_breached": l1_breached,
        "l1_status": l1_status,
        "l2_status": l2_status,
        "vendor_status": vendor_status,
        "vendor_engaged": vendor_engaged,
    }


def _patch(
    *,
    current_version: str,
    target_version: str,
    rollback_validated: bool,
    degraded_node: bool,
    vendor_coverage_confirmed: bool,
    backup_fresh: bool,
    compatibility: str,
    security_urgency: str,
    cluster_redundancy: str,
    capacity_during_upgrade: str,
    known_defects: list[str],
    test_evidence: str,
) -> dict[str, Any]:
    """Readiness inputs; every displayed string is derived from the same booleans."""
    return {
        "current_version": current_version,
        "target_version": target_version,
        "compatibility": compatibility,
        "security_urgency": security_urgency,
        "backup_readiness": "Within policy age" if backup_fresh else "Backup exceeds policy age",
        "backup_fresh": backup_fresh,
        "cluster_redundancy": cluster_redundancy,
        "degraded_node": degraded_node,
        "capacity_during_upgrade": capacity_during_upgrade,
        "rollback_package": "Validated" if rollback_validated else "Not validated",
        "rollback_validated": rollback_validated,
        "vendor_coverage": "Confirmed" if vendor_coverage_confirmed else "Unconfirmed",
        "vendor_coverage_confirmed": vendor_coverage_confirmed,
        "maintenance_window": "2026-08-02 01:00–03:00 UTC",
        "known_defects": known_defects,
        "test_evidence": test_evidence,
    }


def _common() -> dict[str, Any]:
    """Standing records that are deliberately independent of the change under assurance."""
    return {
        "problem": {
            "incident_count": 14,
            "signature": "Diameter timeout after nightly database synchronization",
            "resources": ["UDM-A", "UDM-B"],
            "average_restoration_minutes": 41,
            "known_error_match": "None confirmed",
            "workaround": "Restart synchronization service",
            "engineer_hours_monthly": 38,
            "priority": "Priority 2",
            "corrective_owner": "Problem Manager",
            "due_date": "2026-08-15",
            "recurrence_after_closure": 3,
            "suspected_product_defect": True,
            "rca_questions": [
                "Why do timeouts follow synchronization?",
                "Which resource limit is exhausted?",
                "Why does the workaround restore service?",
            ],
        },
        "automation": {
            "monthly_transactions": 420,
            "manual_minutes_per_transaction": 45,
            "estimated_engineer_hours": 315,
            "automation_coverage_percent": 70,
            "engineer_hours_released": 220,
            "manual_touch_reduction_percent": 70,
            "expected_mttr_contribution_minutes": 12,
            "audit_improvement": "Evidence generated consistently",
            "sla_risk_reduction": "Earlier guardrail visibility",
            "complexity": "Medium",
            "operational_risk": "Low with read-only scope",
            "reversibility": "High",
            "data_readiness": "Medium",
            "standardization_readiness": "High",
            "recommended_phase": "Phase 1: evidence collection and validation",
        },
        "security": {
            "privileged_access_approved": True,
            "command_allowlist_passed": True,
            "embedded_credentials_check": True,
            "segregation_of_duties": True,
            "audit_logging": True,
            "rollback_authority": True,
            "customer_approval": True,
            "change_approval": True,
            "critical_violation": False,
            "data_classification": "Synthetic / Public",
            "external_data_transfer": False,
        },
    }


def _scenario_one() -> Scenario:
    change = Change(
        change_id="CH-SYN-1001",
        change_type="NTP configuration update",
        scope="Synthetic subscriber database cluster",
        affected_services=["Authentication Service"],
        affected_resources=["SUBDB-A", "SUBDB-B", "AUTH-SVC-01"],
        domain="Core / Database",
        classification="Minor",
        risk_level="Medium",
        planned_start=BASE_TIME + timedelta(minutes=50),
        planned_end=BASE_TIME + timedelta(minutes=80),
        implementation_status="Successful",
        precheck_status="Passed",
        postcheck_status="Observation",
        rollback_plan_validated=True,
    )
    common = _common()
    common["incident"] = _incident(
        change.change_id,
        severity="Minor",
        status="Under observation",
        declared=False,
        mttd_minutes=5,
        mtta_minutes=8,
        current_mttr_minutes=22,
        incident_commander="L2 Engineer",
        workstreams=["Telemetry"],
        workaround="Not required; service unaffected",
        communication_cadence="Not activated",
        restoration_status="Service unaffected; telemetry collection recovering",
        next_escalation="None required while service indicators stay healthy",
    )
    common["sla_wla"] = _sla_wla(
        elapsed_minutes=35,
        l1_breached=False,
        l1_status="Within target",
        l2_status="Within target",
        vendor_status="Not engaged",
        vendor_engaged=False,
    )
    common["configuration"] = {
        "approved_target": "4.3.2",
        "observed": {"SUBDB-A": "4.3.2", "SUBDB-B": "4.3.2", "AUTH-SVC-01": "4.2.9"},
        "cmdb_state": "All nodes 4.3.2",
        "last_reconciliation": "2026-07-28 08:30 UTC",
    }
    common["patch"] = _patch(
        current_version="4.2.9",
        target_version="4.3.2",
        rollback_validated=True,
        degraded_node=False,
        vendor_coverage_confirmed=True,
        backup_fresh=True,
        compatibility="Validated",
        security_urgency="Medium",
        cluster_redundancy="Full redundancy available",
        capacity_during_upgrade="46% headroom",
        known_defects=[],
        test_evidence="Complete",
    )
    kpis = {
        "PM Data Completeness": _series("pm_data_completeness", 100, 100, 95, "%", "TEL", missing=range(12, 14)),
        "Authentication Success": _series("authentication_success_rate", 98.8, 98.8, 95, "%", "KPI", seed_offset=1),
        "Diameter Success": _series("diameter_success_rate", 99.2, 99.1, 98, "%", "KPI", seed_offset=2),
        "Reachability": _series("node_reachability", 100, 100, 99, "%", "TOP", seed_offset=3),
    }
    evidence = [
        Evidence(evidence_id="TEL-013", kind="telemetry", signal="missing_pm_interval"),
        Evidence(evidence_id="KPI-020", kind="service_kpi", signal="authentication_success", value=98.8),
        Evidence(evidence_id="TST-001", kind="synthetic_test", signal="registration", value=True),
        Evidence(evidence_id="TOP-020", kind="reachability", signal="nodes_reachable", value=True),
    ]
    return Scenario(
        scenario_id="SCN-001",
        name="Scenario 1 — Missing Statistics Without Service Impact",
        short_name="1 · Missing Statistics",
        purpose="Show that an observability gap is not automatically a service outage.",
        change=change,
        kpis=kpis,
        evidence=evidence,
        alarms=[{"id": "ALM-101", "severity": "Warning", "text": "PM feed delayed"}],
        logs=[{"id": "LOG-101", "level": "INFO", "text": "NTP update completed"}],
        telemetry_events=[{"id": "TEL-013", "event": "Two missing ROPs", "recovered": True}],
        topology=[
            {"source": "SUBDB-A", "target": "AUTH-SVC-01"},
            {"source": "SUBDB-B", "target": "AUTH-SVC-01"},
        ],
        services=["Authentication Service"],
        resources=change.affected_resources,
        mandatory_evidence=["precheck", "postcheck", "service_test", "rollback_plan"],
        present_evidence=["precheck", "service_test", "rollback_plan"],
        expected_classification="Observability Degradation — No Confirmed Service Impact",
        expected_recommendation=Action.CONTINUE_OBSERVATION,
        **common,
    )


def _scenario_two() -> Scenario:
    change = Change(
        change_id="CH-SYN-1002",
        change_type="Planned node isolation",
        scope="Synthetic messaging pool",
        affected_services=["Messaging Service"],
        affected_resources=["MSG-NODE-1", "MSG-NODE-2", "MSG-NODE-3"],
        domain="VAS / Messaging",
        classification="Major",
        risk_level="Medium",
        planned_start=BASE_TIME + timedelta(minutes=50),
        planned_end=BASE_TIME + timedelta(minutes=90),
        implementation_status="Successful",
        precheck_status="Passed",
        postcheck_status="Passed with expected redistribution",
        rollback_plan_validated=True,
        planned_topology_change=True,
    )
    common = _common()
    common["incident"] = _incident(
        change.change_id,
        severity="Informational",
        status="Not raised — approved change",
        declared=False,
        mttd_minutes=4,
        mtta_minutes=6,
        current_mttr_minutes=0,
        incident_commander="Change Approver",
        workstreams=["Capacity"],
        workaround="Not required; behaviour is the approved new normal",
        communication_cadence="Not activated",
        restoration_status="No restoration required",
        next_escalation="None required while capacity headroom stays above guardrail",
    )
    common["sla_wla"] = _sla_wla(
        elapsed_minutes=20,
        l1_breached=False,
        l1_status="Within target",
        l2_status="Within target",
        vendor_status="Not engaged",
        vendor_engaged=False,
    )
    common["configuration"] = {
        "approved_target": "4.3.2",
        "observed": {"MSG-NODE-1": "4.3.2", "MSG-NODE-2": "4.3.2", "MSG-NODE-3": "4.3.2"},
        "cmdb_state": "All nodes 4.3.2 · planned isolation recorded",
        "last_reconciliation": "2026-07-28 09:55 UTC",
    }
    common["patch"] = _patch(
        current_version="4.2.9",
        target_version="4.3.2",
        rollback_validated=True,
        degraded_node=True,
        vendor_coverage_confirmed=True,
        backup_fresh=True,
        compatibility="Validated",
        security_urgency="Medium",
        cluster_redundancy="One node isolated by the approved change",
        capacity_during_upgrade="38% headroom",
        known_defects=[],
        test_evidence="Complete",
    )
    kpis = {
        "Isolated Node Traffic": _series("node_traffic", 34, 0, None, "%", "KPI"),
        "Remaining Node CPU": _series("cpu_utilization", 34, 52, 70, "%", "CAP", seed_offset=1),
        "Service Success": _series("service_success_rate", 99.1, 99.0, 98, "%", "KPI", seed_offset=2),
        "Capacity Headroom": _series("capacity_headroom", 52, 38, 30, "%", "CAP", seed_offset=3),
    }
    evidence = [
        Evidence(evidence_id="CHG-201", kind="change", signal="planned_isolation", value=True),
        Evidence(evidence_id="KPI-220", kind="service_kpi", signal="service_success", value=99.0),
        Evidence(evidence_id="CAP-220", kind="capacity", signal="headroom", value=38.0),
        Evidence(evidence_id="CUS-201", kind="customer", signal="complaints", value=0),
    ]
    return Scenario(
        scenario_id="SCN-002",
        name="Scenario 2 — Expected New Normal After Node Isolation",
        short_name="2 · New Normal",
        purpose="Show that an expected KPI shift is not automatically an incident.",
        change=change,
        kpis=kpis,
        evidence=evidence,
        alarms=[{"id": "ALM-201", "severity": "Info", "text": "Redundancy reduced as planned"}],
        logs=[{"id": "LOG-201", "level": "INFO", "text": "Node isolation approved and completed"}],
        telemetry_events=[],
        topology=[
            {"source": "MSG-NODE-1", "target": "Messaging Service"},
            {"source": "MSG-NODE-2", "target": "Messaging Service"},
            {"source": "MSG-NODE-3", "target": "Messaging Service"},
        ],
        services=["Messaging Service"],
        resources=change.affected_resources,
        mandatory_evidence=["precheck", "postcheck", "capacity", "topology_approval"],
        present_evidence=["precheck", "postcheck", "capacity", "topology_approval"],
        expected_classification="Expected Topology-Driven Traffic Redistribution",
        expected_recommendation=Action.ACCEPT_NEW_BASELINE,
        **common,
    )


def _scenario_three() -> Scenario:
    change = Change(
        change_id="CH-SYN-1003",
        change_type="Synthetic routing-configuration update",
        scope="IMS/Core-like session-routing path",
        affected_services=["Registration Service", "Session Service"],
        affected_resources=["CORE-ROUTER-2", "SESSION-SVC-01", "AUTH-SVC-02"],
        domain="IMS / Core",
        classification="Major",
        risk_level="High",
        planned_start=BASE_TIME + timedelta(minutes=50),
        planned_end=BASE_TIME + timedelta(minutes=80),
        implementation_status="Script successful",
        precheck_status="Passed",
        postcheck_status="Failed service guardrail",
        rollback_plan_validated=True,
    )
    common = _common()
    common["incident"] = _incident(
        change.change_id,
        severity="Major",
        status="Active",
        declared=True,
        mttd_minutes=5,
        mtta_minutes=8,
        current_mttr_minutes=167,
        incident_commander="Incident Commander",
        workstreams=["Core", "Transport", "Vendor"],
        workaround="Approved rollback plan",
        communication_cadence="Every 30 minutes",
        restoration_status="Assessment in progress",
        next_escalation="Operations Manager and Vendor Duty Manager",
    )
    common["sla_wla"] = _sla_wla(
        elapsed_minutes=167,
        l1_breached=True,
        l1_status="Breached by 11 minutes",
        l2_status="At risk",
        vendor_status="Response pending",
        vendor_engaged=True,
    )
    common["configuration"] = {
        "approved_target": "routing-v42",
        "observed": {
            "CORE-ROUTER-2": "routing-v43",
            "SESSION-SVC-01": "routing-v42",
            "AUTH-SVC-02": "routing-v42",
        },
        "cmdb_state": "routing-v42",
        "last_reconciliation": "2026-07-28 08:30 UTC",
    }
    common["patch"] = _patch(
        current_version="4.2.9",
        target_version="4.3.2",
        rollback_validated=False,
        degraded_node=True,
        vendor_coverage_confirmed=False,
        backup_fresh=False,
        compatibility="Validated with blocker",
        security_urgency="High",
        cluster_redundancy="One node degraded",
        capacity_during_upgrade="31% headroom",
        known_defects=["SYN-DEF-17"],
        test_evidence="Partial",
    )
    kpis = {
        "Registration Success": _series("registration_success_rate", 98.7, 84.0, 95, "%", "KPI", seed_offset=1),
        "Diameter Timeout": _series("diameter_timeout_rate", 0.8, 2.6, 2.0, "%", "KPI", seed_offset=2),
        "Synthetic Service Test": _series("synthetic_test_success", 100, 0, 99, "%", "TST", seed_offset=3),
        "Node Reachability": _series("node_reachability", 100, 100, 99, "%", "TOP", seed_offset=4),
        "Customer Complaints": _series("customer_complaints", 0, 17, 5, "count", "CUS", seed_offset=5),
    }
    evidence = [
        Evidence(
            evidence_id="KPI-320",
            kind="service_kpi",
            signal="registration_success_rate",
            value=84.0,
            baseline=98.7,
            unit="%",
        ),
        Evidence(
            evidence_id="KPI-321",
            kind="service_kpi",
            signal="diameter_timeout_rate",
            value=2.6,
            baseline=0.8,
            unit="%",
        ),
        Evidence(evidence_id="TST-320", kind="synthetic_test", signal="service_test", value=False),
        Evidence(evidence_id="CUS-320", kind="customer", signal="complaints", value=17),
        Evidence(evidence_id="TOP-320", kind="reachability", signal="nodes_reachable", value=True),
        Evidence(evidence_id="CHG-320", kind="change", signal="resource_scope_match", value=True),
    ]
    return Scenario(
        scenario_id="SCN-003",
        name="Scenario 3 — Confirmed Service Degradation Requiring Rollback",
        short_name="3 · Service Degradation",
        purpose="Show that successful execution does not prove service success.",
        change=change,
        kpis=kpis,
        evidence=evidence,
        alarms=[
            {"id": "ALM-301", "severity": "Critical", "text": "Registration guardrail breached"},
            {"id": "ALM-302", "severity": "Major", "text": "Diameter timeout rate elevated"},
        ],
        logs=[
            {"id": "LOG-301", "level": "INFO", "text": "Execution script returned Successful"},
            {"id": "LOG-302", "level": "ERROR", "text": "Synthetic registration test failed"},
        ],
        telemetry_events=[],
        topology=[
            {"source": "CORE-ROUTER-2", "target": "SESSION-SVC-01"},
            {"source": "SESSION-SVC-01", "target": "Registration Service"},
            {"source": "AUTH-SVC-02", "target": "Registration Service"},
        ],
        services=["Registration Service", "Session Service"],
        resources=change.affected_resources,
        mandatory_evidence=[
            "precheck",
            "postcheck",
            "service_test",
            "rollback_plan",
            "customer_signal",
        ],
        present_evidence=[
            "precheck",
            "postcheck",
            "service_test",
            "rollback_plan",
            "customer_signal",
        ],
        expected_classification="Confirmed Customer-Impacting Service Degradation",
        expected_recommendation=Action.INITIATE_APPROVED_ROLLBACK,
        **common,
    )


def all_scenarios() -> dict[str, Scenario]:
    return {item.scenario_id: item for item in (_scenario_one(), _scenario_two(), _scenario_three())}


def get_scenario(scenario_id: str) -> Scenario:
    try:
        return all_scenarios()[scenario_id]
    except KeyError as error:
        raise ValueError(f"Unknown synthetic scenario: {scenario_id}") from error
