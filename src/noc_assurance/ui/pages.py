"""Exactly five connected Streamlit application pages."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from noc_assurance.config import Settings
from noc_assurance.engines.automation_value import calculate_automation_value
from noc_assurance.engines.configuration_compliance import assess_configuration
from noc_assurance.engines.data_quality import assess_data_quality
from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.engines.patch_readiness import assess_patch_readiness
from noc_assurance.engines.problem_detection import detect_problem_pattern
from noc_assurance.engines.sla_wla import assess_sla_wla
from noc_assurance.engines.statistics import analyze_kpis
from noc_assurance.governance import execute_human_decision
from noc_assurance.llm import CallBudget, explain_with_fallback
from noc_assurance.models import Action, Assessment, Scenario
from noc_assurance.reports import build_pdf_report
from noc_assurance.repositories import StateRepository
from noc_assurance.synthetic import get_scenario
from noc_assurance.ui.charts import kpi_chart
from noc_assurance.ui.components import (
    dataframe_config,
    render_brand,
    render_calculation_details,
    render_metric_with_help,
    render_operational_guidance,
    render_section_header,
    render_status_with_help,
)
from noc_assurance.ui.guidance import OPERATIONAL_GUIDANCE
from noc_assurance.ui.sidebar import ensure_session


def _context() -> tuple[Settings, StateRepository, Scenario, Assessment]:
    settings: Settings = st.session_state.app_settings
    repository: StateRepository = st.session_state.repository
    scenario = get_scenario(str(st.session_state.get("scenario_id", "SCN-003")))
    return settings, repository, scenario, assess_scenario(scenario)


def _header(title: str, settings: Settings) -> None:
    st.title(title)
    render_brand(
        settings.app_mode.value.replace("_", " ").title(),
        "In use · synthetic context only" if settings.external_llm_ready else "Disabled / offline",
    )


def overview_page() -> None:
    settings, repository, scenario, assessment = _context()
    _header("NOC Command Overview", settings)
    render_operational_guidance(OPERATIONAL_GUIDANCE["overview"])

    with st.expander("Operational filters", expanded=False):
        columns = st.columns(5)
        columns[0].multiselect("Severity", ["Critical", "Major", "Warning"], help="Filter priority items.")
        columns[1].multiselect("Domain", ["Core", "VAS", "OSS", "Cloud"], help="Filter by domain.")
        columns[2].multiselect("Service", scenario.services, help="Filter by affected service.")
        columns[3].multiselect("Status", ["Open", "At risk", "Observation"], help="Filter by state.")
        columns[4].text_input("Scenario", value=scenario.short_name, disabled=True)
        st.button("Reset Filters", help="Clear overview-only filters.")

    metric_row = st.columns(6)
    with metric_row[0]:
        render_metric_with_help("Active Incidents", "1", "active_incidents", delta="Major")
    with metric_row[1]:
        render_metric_with_help("Changes in Progress", "1", "changes_in_progress")
    with metric_row[2]:
        impacted = len(scenario.services) if assessment.service_impact.value == "confirmed" else 0
        render_metric_with_help("Impacted Services", impacted, "customer_impact")
    with metric_row[3]:
        render_metric_with_help("SLA Risks", "1", "sla_remaining", delta="73 min")
    with metric_row[4]:
        render_metric_with_help("WLA Risks", "2", "wla_status", delta="L1 breached")
    with metric_row[5]:
        critical = sum(item["severity"] == "Critical" for item in scenario.alarms)
        render_metric_with_help("Critical Alarms", critical, "critical_alarms")

    quality = assess_data_quality(scenario)
    secondary = st.columns(6)
    with secondary[0]:
        render_metric_with_help("Data Quality", f"{quality.score:.0f}/100", "data_quality_score")
    with secondary[1]:
        render_metric_with_help(
            "Telemetry Freshness",
            quality.status.value.title(),
            "telemetry_freshness",
        )
    with secondary[2]:
        render_metric_with_help("Automation", "Read-only", "automation_coverage")
    with secondary[3]:
        render_metric_with_help("Problem Records", "1", "problem_record")
    with secondary[4]:
        render_metric_with_help("Vendor Escalations", "1", "vendor_escalation_pack")
    with secondary[5]:
        render_metric_with_help("Readiness Alerts", "4", "patch_readiness_score")

    render_section_header("Priority Operational Queue", "service_impact")
    queue = pd.DataFrame(
        [
            {
                "priority": "P1",
                "record": scenario.change.change_id,
                "domain": scenario.change.domain,
                "condition": assessment.classification,
                "recommended_control": assessment.recommended_action.value.replace("_", " ").title(),
                "owner": assessment.required_approver,
            },
            {
                "priority": "P2",
                "record": "PRB-SYN-014",
                "domain": "Core / Database",
                "condition": "14 recurring incidents in 30 days",
                "recommended_control": "Open Priority Problem Record",
                "owner": "Problem Manager",
            },
            {
                "priority": "P2",
                "record": "PATCH-SYN-432",
                "domain": "Cloud Infrastructure",
                "condition": "Readiness score 68 — Not Ready",
                "recommended_control": "Resolve four hard blockers",
                "owner": "Change Approver",
            },
        ]
    )
    st.dataframe(
        queue,
        width="stretch",
        hide_index=True,
        column_config=dataframe_config(
            {
                "priority": "Synthetic operational priority.",
                "record": "Selectable synthetic record identifier.",
                "domain": "Responsible operational domain.",
                "condition": "Evidence-derived condition.",
                "recommended_control": "Next governed operational step.",
                "owner": "Accountable simulated role.",
            }
        ),
        on_select="rerun",
        selection_mode="single-row",
    )

    left, right = st.columns([3, 2])
    with left:
        render_section_header(
            "Service Health",
            "service_health",
            guidance_note=OPERATIONAL_GUIDANCE["reachability"],
        )
        service_rows = [
            {
                "signal": item.signal.replace("_", " ").title(),
                "value": item.value,
                "evidence_id": item.evidence_id,
                "interpretation": item.supports or item.kind.replace("_", " ").title(),
            }
            for item in scenario.evidence
        ]
        st.dataframe(pd.DataFrame(service_rows), hide_index=True, width="stretch")
    with right:
        render_section_header("SLA / WLA Exposure", "sla_remaining")
        render_status_with_help("Customer SLA remaining", "01:13", "sla_remaining", "risk")
        render_status_with_help("L1 validation WLA", "Breached by 11 min", "wla_status", "critical")
        render_status_with_help("Vendor response", "Pending", "vendor_response", "risk")

    render_section_header("Recent Human Decisions", "audit_trail")
    records = repository.list_audit(ensure_session())
    if records:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "sequence": record.sequence,
                        "timestamp": record.timestamp,
                        "role": record.user_role,
                        "action": record.selected_action,
                        "status": record.approval_status,
                    }
                    for record in records[-8:]
                ]
            ),
            hide_index=True,
            width="stretch",
        )
    else:
        st.caption("No human decisions recorded in this session yet.")
    render_calculation_details(
        "Overview assessment",
        {"data_quality": quality.model_dump(), "assessment": assessment.model_dump(mode="json")},
    )


def change_assurance_page() -> None:
    settings, repository, scenario, assessment = _context()
    _header("AI-Assisted Change Assurance", settings)
    change = scenario.change

    top = st.columns([2, 2, 2, 2])
    top[0].metric("Change ID", change.change_id, help="Synthetic change identifier.")
    top[1].metric("Domain", change.domain, help="Operational ownership domain.")
    top[2].metric("Risk", change.risk_level, help="Pre-change governed risk level.")
    top[3].metric(
        "Implementation",
        change.implementation_status,
        help="Command/script completion is not proof of service success.",
    )
    details = st.columns(2)
    with details[0]:
        render_status_with_help("Scope", change.scope, "change_risk")
        st.write("**Affected services:**", ", ".join(change.affected_services))
        st.write("**Affected resources:**", ", ".join(change.affected_resources))
        st.write("**Classification:**", change.classification)
    with details[1]:
        render_status_with_help(
            "Planned window",
            f"{change.planned_start:%H:%M}–{change.planned_end:%H:%M} UTC",
            "change_correlation",
        )
        st.write("**Pre-check:**", change.precheck_status)
        st.write("**Post-check:**", change.postcheck_status)
        st.write("**Rollback plan:**", "Validated" if change.rollback_plan_validated else "Blocked")

    render_section_header(
        "KPI Baseline vs Current",
        "rolling_baseline",
        guidance_note=OPERATIONAL_GUIDANCE["reachability"],
    )
    chart_tabs = st.tabs(list(scenario.kpis))
    for tab, (name, points) in zip(chart_tabs, scenario.kpis.items(), strict=True):
        with tab:
            st.plotly_chart(kpi_chart(name, points), width="stretch")

    findings = analyze_kpis(scenario)
    evidence_tab, telemetry_tab, control_tab = st.tabs(["Evidence", "Telemetry & Statistics", "Rules & Guardrails"])
    with evidence_tab:
        left, right = st.columns(2)
        with left:
            st.markdown("**Alarms**")
            st.dataframe(pd.DataFrame(scenario.alarms), hide_index=True, width="stretch")
            st.markdown("**Logs**")
            st.dataframe(pd.DataFrame(scenario.logs), hide_index=True, width="stretch")
        with right:
            st.markdown("**Mandatory evidence**")
            evidence_rows = [
                {
                    "evidence": item,
                    "status": "Present" if item in scenario.present_evidence else "Missing",
                }
                for item in scenario.mandatory_evidence
            ]
            st.dataframe(pd.DataFrame(evidence_rows), hide_index=True, width="stretch")
            st.markdown("**Contradictory evidence**")
            st.write(assessment.contradictory_evidence or ["None"])
    with telemetry_tab:
        quality = assess_data_quality(scenario)
        render_status_with_help(
            "Data quality",
            f"{quality.score:.1f}/100 · {quality.status.value.title()}",
            "data_quality_score",
            "risk" if quality.status.value != "healthy" else "",
        )
        st.dataframe(
            pd.DataFrame([item.model_dump() for item in findings.values()]),
            hide_index=True,
            width="stretch",
        )
    with control_tab:
        st.markdown("**Rollback guardrails**")
        st.write("Registration Success ≥ 95% · Diameter Timeout ≤ 2%")
        st.markdown("**Deterministic rule matches**")
        for rule in assessment.rule_matches:
            st.code(rule)

    render_section_header(
        "Explainable Recommendation",
        "ai_recommendation",
        guidance_note=OPERATIONAL_GUIDANCE["independent_signals"],
    )
    explanation_key = f"explanation_{scenario.scenario_id}_{settings.app_mode.value}"
    if "llm_budget" not in st.session_state:
        st.session_state.llm_budget = CallBudget(settings.max_llm_calls_per_session)
    if explanation_key not in st.session_state:
        st.session_state[explanation_key] = explain_with_fallback(
            settings,
            assessment,
            scenario,
            st.session_state.llm_budget,
        )
    explanation = st.session_state[explanation_key]
    decision_cols = st.columns([3, 2])
    with decision_cols[0]:
        level = "critical" if assessment.recommended_action == Action.INITIATE_APPROVED_ROLLBACK else "risk"
        render_status_with_help(
            "Deterministic decision",
            assessment.classification,
            "deterministic_rule",
            level,
        )
        st.markdown(explanation.summary)
        for reason in explanation.rationale:
            st.markdown(f"- {reason}")
        st.caption(f"Explanation provider: {explanation.provider}")
        st.warning(explanation.uncertainty)
    with decision_cols[1]:
        render_metric_with_help(
            "Calculated Confidence",
            f"{assessment.confidence:.0%}",
            "confidence_score",
        )
        st.markdown("**Evidence IDs**")
        st.code(", ".join(assessment.evidence_ids), language=None)
        if assessment.missing_evidence:
            st.error("Missing: " + ", ".join(assessment.missing_evidence))

    render_calculation_details(
        "Decision and confidence",
        {
            "formula": (
                "20% completeness + 15% independent signals + 15% analytics/rule agreement "
                "+ 10% resource match + 10% timing + 15% data quality + 10% customer signal "
                "+ 5% topology − contradiction penalties"
            ),
            "confidence": assessment.confidence_breakdown.model_dump(),
            "rules": assessment.rule_matches,
            "missing_evidence": assessment.missing_evidence,
            "contradictions": assessment.contradictory_evidence,
            "statistical_findings": assessment.statistical_findings,
        },
    )

    render_section_header(
        "Human Decision",
        "human_approval",
        guidance_note=OPERATIONAL_GUIDANCE["rollback"],
    )
    action_labels = {
        "Approve Closure": Action.APPROVE_CLOSURE,
        "Continue Observation": Action.CONTINUE_OBSERVATION,
        "Escalate": Action.ESCALATE,
        "Initiate Approved Rollback": Action.INITIATE_APPROVED_ROLLBACK,
        "Reject Closure Due to Missing Evidence": Action.REJECT_CLOSURE,
    }
    with st.form("human_decision_form"):
        selected_label = st.selectbox(
            "Controlled action",
            list(action_labels),
            index=list(action_labels).index(
                "Initiate Approved Rollback"
                if assessment.recommended_action == Action.INITIATE_APPROVED_ROLLBACK
                else "Continue Observation"
            ),
            help=(
                "Records a governed simulated state transition. Required role and preconditions "
                "are validated; no live action is available."
            ),
        )
        selected = action_labels[selected_label]
        st.caption(
            f"Required role: {assessment.required_approver} for high-risk action · "
            "Reversible record · Additional approval enforced by policy"
        )
        rationale = st.text_area(
            "Human rationale",
            placeholder="Reference service, customer, correlation, and guardrail evidence.",
            help="Mandatory accountable reasoning stored with exact Evidence IDs.",
        )
        submitted = st.form_submit_button("Record Human Decision", type="primary")
    if submitted:
        outcome = execute_human_decision(
            repository,
            ensure_session(),
            scenario,
            assessment,
            str(st.session_state.simulated_role),
            selected,
            rationale,
        )
        st.session_state.decision_result = outcome
        if outcome.approved:
            st.success(
                f"Approved simulated decision recorded as audit #{outcome.audit_sequence}. No network action occurred."
            )
        else:
            st.error("Decision blocked: " + "; ".join(outcome.blockers))

    pack = build_pdf_report(
        "change_assurance",
        scenario,
        assessment,
        repository.list_audit(ensure_session()),
    )
    st.download_button(
        "Export Change Assurance Evidence Pack",
        data=pack,
        file_name=f"{scenario.change.change_id.lower()}_change_assurance.pdf",
        mime="application/pdf",
        help="Portable synthetic evidence package with governance and audit context.",
    )


def incident_problem_vendor_page() -> None:
    settings, repository, scenario, assessment = _context()
    _header("Incident, Problem, and Vendor Control", settings)
    incident_tab, problem_tab, vendor_tab = st.tabs(
        ["Incident Management", "Problem Intelligence", "Vendor Escalation"]
    )
    with incident_tab:
        render_section_header("Major Incident Control", "incident_severity")
        incident = scenario.incident
        metrics = st.columns(5)
        with metrics[0]:
            render_metric_with_help("Incident", incident["incident_id"], "active_incidents")
        with metrics[1]:
            render_metric_with_help("Severity", incident["severity"], "incident_severity")
        with metrics[2]:
            render_metric_with_help("MTTD", f"{incident['mttd_minutes']} min", "mttd")
        with metrics[3]:
            render_metric_with_help("MTTA", f"{incident['mtta_minutes']} min", "mtta")
        with metrics[4]:
            render_metric_with_help("Current MTTR", f"{incident['current_mttr_minutes']} min", "mttr")
        st.write(
            f"**Customer impact:** {assessment.service_impact.value.title()}  \n"
            f"**Affected services:** {', '.join(scenario.services)}  \n"
            f"**Affected regions:** {', '.join(incident['affected_regions'])}  \n"
            f"**Incident Commander:** {incident['incident_commander']}  \n"
            f"**Assigned workstreams:** {', '.join(incident['workstreams'])}  \n"
            f"**Workaround:** {incident['workaround']}  \n"
            f"**Communication cadence:** {incident['communication_cadence']}  \n"
            f"**Restoration:** {incident['restoration_status']}  \n"
            f"**Related change:** {scenario.change.change_id}  \n"
            f"**Next escalation:** {incident['next_escalation']}"
        )
        with st.form("major_incident_form"):
            rationale = st.text_area(
                "Major Incident rationale",
                value="Confirmed customer impact requires coordinated command and communications.",
                help="Accountable reason recorded in the append-only audit.",
            )
            declare = st.form_submit_button("Declare Simulated Major Incident", type="primary")
        if declare:
            outcome = execute_human_decision(
                repository,
                ensure_session(),
                scenario,
                assessment,
                str(st.session_state.simulated_role),
                Action.DECLARE_MAJOR_INCIDENT,
                rationale,
            )
            if outcome.approved:
                st.success(
                    f"Simulated Major Incident recorded as audit #{outcome.audit_sequence}. "
                    "No external ticket was created."
                )
            else:
                st.error("Blocked: " + "; ".join(outcome.blockers))

    with problem_tab:
        render_section_header("Recurring Problem Pattern", "problem_record")
        problem = scenario.problem
        result = detect_problem_pattern(
            int(problem["incident_count"]),
            int(problem["average_restoration_minutes"]),
            float(problem["engineer_hours_monthly"]),
            str(problem["signature"]),
        )
        cols = st.columns(4)
        cols[0].metric("Incidents / 30 days", result.incident_count, help=get_h("problem_record"))
        cols[1].metric("Average restoration", "41 min", help=get_h("mttr"))
        cols[2].metric("Engineer effort", "38 h/month", help=get_h("engineer_hours_released"))
        cols[3].metric("Problem priority", result.priority, help=get_h("problem_record"))
        st.info(" → ".join(result.recommendation))
        st.write(
            f"**Common signature:** {problem['signature']}  \n"
            f"**Affected resources:** {', '.join(problem['resources'])}  \n"
            f"**Known error match:** {problem['known_error_match']}  \n"
            f"**Recurring workaround:** {problem['workaround']}  \n"
            f"**Corrective owner / due:** {problem['corrective_owner']} / {problem['due_date']}  \n"
            f"**Recurrence after closure:** {problem['recurrence_after_closure']}  \n"
            f"**Suspected product defect:** {problem['suspected_product_defect']}"
        )
        with st.expander("Required RCA questions"):
            for question in problem["rca_questions"]:
                st.write("•", question)

    with vendor_tab:
        render_section_header(
            "Vendor Escalation Evidence",
            "vendor_escalation_pack",
            guidance_note=OPERATIONAL_GUIDANCE["vendor"],
        )
        vendor_fields = pd.DataFrame(
            [
                ("Business impact", assessment.classification),
                ("Affected services", ", ".join(scenario.services)),
                ("Affected regions", ", ".join(scenario.incident["affected_regions"])),
                ("Severity", assessment.severity),
                ("SLA exposure", "73 minutes remaining"),
                ("Recent change", scenario.change.change_id),
                ("Software / configuration", json.dumps(scenario.configuration["observed"])),
                ("Troubleshooting", "Pre-check, post-check, KPI and synthetic-test correlation"),
                ("Workaround", scenario.incident["workaround"]),
                ("Requested action", "Analyze evidence and propose next diagnostics"),
                ("Required response", "Per vendor WLA; response pending"),
                ("Named owner", "Vendor Manager"),
                ("Acknowledgment / defect / ETA", "Pending / Not assigned / Pending"),
                ("Escalation level", "Duty Manager"),
                ("Missing evidence", ", ".join(assessment.missing_evidence) or "None"),
            ],
            columns=["field", "value"],
        )
        st.dataframe(vendor_fields, hide_index=True, width="stretch")
        if st.button(
            "Generate Vendor Escalation Pack",
            type="primary",
            help=get_h("vendor_escalation_pack"),
        ):
            st.session_state[f"vendor_pack_{scenario.scenario_id}"] = build_pdf_report(
                "vendor_escalation",
                scenario,
                assessment,
                repository.list_audit(ensure_session()),
            )
            st.success("Synthetic vendor pack generated locally; nothing was sent externally.")
        key = f"vendor_pack_{scenario.scenario_id}"
        if key in st.session_state:
            st.download_button(
                "Download Vendor Escalation Pack",
                st.session_state[key],
                file_name=f"{scenario.change.change_id.lower()}_vendor_escalation.pdf",
                mime="application/pdf",
            )


def governance_readiness_page() -> None:
    settings, _repository, scenario, _assessment = _context()
    _header("Governance and Readiness", settings)

    render_section_header("SLA and WLA Control", "sla_remaining")
    sla = assess_sla_wla(167, 240, True)
    sla_cols = st.columns(5)
    sla_cols[0].metric("Customer target", "4 h", help=get_h("sla_remaining"))
    sla_cols[1].metric("Elapsed", "2 h 47 min", help=get_h("sla_remaining"))
    sla_cols[2].metric("Remaining", "1 h 13 min", help=get_h("sla_remaining"))
    sla_cols[3].metric("L1 WLA", "Breached +11 min", help=get_h("wla_status"))
    sla_cols[4].metric("L2 / Vendor", "At risk / Pending", help=get_h("wla_status"))
    st.warning(f"{sla.recommendation}. Owner: Operations Manager. Deadline: before SLA expiry.")

    render_section_header("Security and Compliance", "segregation_of_duties")
    security_rows = [
        ("Privileged access approved", scenario.security["privileged_access_approved"]),
        ("Command allowlist passed", scenario.security["command_allowlist_passed"]),
        ("Embedded credentials check", scenario.security["embedded_credentials_check"]),
        ("Segregation of duties", scenario.security["segregation_of_duties"]),
        ("Audit logging", scenario.security["audit_logging"]),
        ("Rollback authority", scenario.security["rollback_authority"]),
        ("Customer approval", scenario.security["customer_approval"]),
        ("Change approval", scenario.security["change_approval"]),
        ("Critical policy violation", scenario.security["critical_violation"]),
        ("Data classification", scenario.security["data_classification"]),
        ("External LLM", "Enabled" if settings.external_llm_ready else "Disabled"),
        ("External data transfer", settings.external_llm_ready),
    ]
    st.dataframe(
        pd.DataFrame(security_rows, columns=["control", "status"]),
        hide_index=True,
        width="stretch",
    )
    st.caption("Any critical security violation blocks simulated execution or closure.")

    render_section_header("Configuration Compliance", "configuration_drift")
    configuration = assess_configuration(
        str(scenario.configuration["approved_target"]),
        dict(scenario.configuration["observed"]),
        str(scenario.configuration["cmdb_state"]),
    )
    config_cols = st.columns(4)
    config_cols[0].metric("Approved target", scenario.configuration["approved_target"], help=get_h("software_version"))
    config_cols[1].metric(
        "Drift",
        "Detected" if configuration.drift_detected else "None",
        help=get_h("configuration_drift"),
    )
    config_cols[2].metric(
        "CMDB",
        "Mismatch" if configuration.cmdb_mismatch else "Reconciled",
        help=get_h("cmdb_reconciliation"),
    )
    config_cols[3].metric(
        "Closure",
        "Blocked" if configuration.closure_blocked else "Allowed",
        help=get_h("mandatory_evidence"),
    )
    st.write("**Drifted resources:**", configuration.drifted_resources or "None")
    st.info(" → ".join(configuration.recommendation))

    render_section_header("Patch and Upgrade Readiness", "patch_readiness_score")
    patch = assess_patch_readiness(False, True, False, False)
    patch_cols = st.columns(4)
    patch_cols[0].metric("Current → target", "4.2.9 → 4.3.2", help=get_h("software_version"))
    patch_cols[1].metric("Readiness score", f"{patch.score}/100", help=get_h("patch_readiness_score"))
    patch_cols[2].metric("Decision", patch.decision, help=get_h("patch_readiness_score"))
    patch_cols[3].metric("Blocking issues", len(patch.blockers), help=get_h("mandatory_evidence"))
    readiness = pd.DataFrame(
        [
            ("Compatibility", scenario.patch["compatibility"]),
            ("Security urgency", scenario.patch["security_urgency"]),
            ("Backup readiness", scenario.patch["backup_readiness"]),
            ("Cluster redundancy", scenario.patch["cluster_redundancy"]),
            ("Capacity during upgrade", scenario.patch["capacity_during_upgrade"]),
            ("Rollback package", scenario.patch["rollback_package"]),
            ("Vendor coverage", scenario.patch["vendor_coverage"]),
            ("Maintenance window", scenario.patch["maintenance_window"]),
            ("Known defects", ", ".join(scenario.patch["known_defects"])),
            ("Test evidence", scenario.patch["test_evidence"]),
        ],
        columns=["control", "synthetic_result"],
    )
    st.dataframe(readiness, hide_index=True, width="stretch")
    for blocker in patch.blockers:
        st.error(blocker)
    render_calculation_details(
        "Readiness controls",
        {
            "patch_formula": "100 − 10 rollback − 8 degraded node − 7 vendor − 7 backup = 68",
            "sla": sla.model_dump(),
            "configuration": configuration.model_dump(),
            "patch": patch.model_dump(),
        },
    )


def transformation_value_page() -> None:
    settings, _repository, scenario, _assessment = _context()
    _header("Transformation Value", settings)
    st.warning(
        "Demonstration Assumptions — operational estimates only. "
        "No production measurement and no financial savings are claimed."
    )
    render_operational_guidance(OPERATIONAL_GUIDANCE["value"])
    automation = scenario.automation
    value = calculate_automation_value(420, 45, 70)
    metrics = st.columns(5)
    metrics[0].metric("Monthly changes", 420, help="Demonstration transaction volume assumption.")
    metrics[1].metric("Manual effort", "45 min/change", help="Demonstration handling-time assumption.")
    metrics[2].metric("Manual capacity", "315 h/month", help=get_h("engineer_hours_released"))
    metrics[3].metric("Automation coverage", "70%", help=get_h("automation_coverage"))
    metrics[4].metric("Hours released", "≈220 h/month", help=get_h("engineer_hours_released"))

    render_section_header("Automation Backlog and Prioritization", "automation_backlog")
    backlog = pd.DataFrame(
        [
            {
                "use_case": "Pre/post-check evidence collection",
                "phase": "Phase 1",
                "value_unit": "Change-closure minutes",
                "complexity": "Medium",
                "risk": "Low",
                "reversibility": "High",
                "human_approval": "Required for conclusion",
            },
            {
                "use_case": "Alarm and KPI correlation",
                "phase": "Phase 1",
                "value_unit": "MTTD minutes",
                "complexity": "Medium",
                "risk": "Low",
                "reversibility": "High",
                "human_approval": "Required for action",
            },
            {
                "use_case": "Vendor evidence-pack generation",
                "phase": "Phase 2",
                "value_unit": "Escalation preparation minutes",
                "complexity": "Low",
                "risk": "Low",
                "reversibility": "High",
                "human_approval": "Required before sending",
            },
            {
                "use_case": "Network remediation",
                "phase": "Out of scope",
                "value_unit": "Not estimated",
                "complexity": "High",
                "risk": "High",
                "reversibility": "Variable",
                "human_approval": "Not implemented",
            },
        ]
    )
    st.dataframe(backlog, hide_index=True, width="stretch")

    render_section_header("Outcome Measurement", "engineer_hours_released")
    outcomes = pd.DataFrame(
        [
            ("Manual touches reduced", "294 per month", "Workflow event count"),
            ("Engineer-hours released", "≈220 per month", "Time study × eligible volume"),
            ("Expected MTTR contribution", "12 minutes", "Before/after incident cohort"),
            ("Audit improvement", automation["audit_improvement"], "Evidence completeness rate"),
            ("SLA risk reduction", automation["sla_risk_reduction"], "At-risk minutes by incident"),
            ("Automation success", "Not yet measured", "Completed evidence runs / attempted runs"),
            ("Repeat incidents", "14 baseline cases", "Recurring signature count"),
        ],
        columns=["measure", "demonstration_assumption", "measurement_method"],
    )
    st.dataframe(outcomes, hide_index=True, width="stretch")
    control_cols = st.columns(4)
    control_cols[0].metric("Implementation complexity", automation["complexity"], help="Delivery effort.")
    control_cols[1].metric("Operational risk", automation["operational_risk"], help=get_h("operational_risk"))
    control_cols[2].metric("Reversibility", automation["reversibility"], help=get_h("reversibility"))
    control_cols[3].metric("Data readiness", automation["data_readiness"], help="Evidence availability.")
    st.info(
        f"Recommended automation phase: **{automation['recommended_phase']}**. "
        "Human approval remains mandatory for operational conclusions and actions."
    )
    render_calculation_details(
        "Transformation assumptions",
        {
            "formula": "420 × 45 minutes ÷ 60 = 315 hours; 315 × 70% = 220.5 hours",
            "calculated": value.model_dump(),
            "measurement_boundary": "Read-only evidence automation; no live execution",
        },
    )


def get_h(key: str) -> str:
    from noc_assurance.ui.hints import get_hint

    return get_hint(key).short
