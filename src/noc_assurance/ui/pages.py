"""Exactly five connected Streamlit application pages."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

import pandas as pd
import streamlit as st

from noc_assurance.adapters import SourceSnapshot, fetch_integration_snapshots
from noc_assurance.config import Settings
from noc_assurance.engines.automation_value import calculate_automation_value
from noc_assurance.engines.configuration_compliance import ConfigurationResult, assess_configuration
from noc_assurance.engines.data_quality import assess_data_quality
from noc_assurance.engines.decision_rules import assess_scenario
from noc_assurance.engines.patch_readiness import PatchReadinessResult, assess_patch_readiness
from noc_assurance.engines.problem_detection import ProblemAssessment, detect_problem_pattern
from noc_assurance.engines.sla_wla import SlaWlaResult, assess_sla_wla
from noc_assurance.engines.statistics import analyze_kpis
from noc_assurance.governance import execute_human_decision
from noc_assurance.llm import CallBudget, OfflineExplanationProvider, explain_with_fallback
from noc_assurance.models import Action, Assessment, Scenario, ServiceImpact
from noc_assurance.reports import build_pdf_report
from noc_assurance.repositories import StateRepository
from noc_assurance.retrieval import retrieve_rag_context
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

FILTER_KEYS = ("filter_severity", "filter_domain", "filter_service", "filter_status")
_DATAFRAME_ROW_HEIGHT = 35


def _table_height(row_count: int) -> int:
    """Size a table to its content so no row hides behind an inner scrollbar."""
    return _DATAFRAME_ROW_HEIGHT * (row_count + 1) + 3


def _yes_no(value: Any) -> str:
    """Keep raw Python booleans out of operator-facing tables."""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _readable(value: str) -> str:
    return value.replace("_", " ").title()


def _joined(values: Iterable[Any]) -> str:
    items = [str(item) for item in values]
    return ", ".join(items) if items else "None"


def _versions(observed: dict[str, Any]) -> str:
    return " · ".join(f"{resource} {version}" for resource, version in observed.items()) or "None"


def _clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _duration(minutes: int) -> str:
    hours, remainder = divmod(minutes, 60)
    if hours and remainder:
        return f"{hours} h {remainder} min"
    return f"{hours} h" if hours else f"{remainder} min"


def _short_status(value: str) -> str:
    """Leading clause only; the full wording stays in the caption beneath."""
    return value.split(" by ")[0].split(" — ")[0].strip()


def _evidence_value(value: float | str | bool | None) -> str:
    if value is None:
        return "Not collected"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


@dataclass(frozen=True)
class OperationalPosture:
    """Every headline number on the Overview and Governance pages comes from here."""

    sla: SlaWlaResult
    patch: PatchReadinessResult
    configuration: ConfigurationResult
    problem: ProblemAssessment
    wla_risks: int
    vendor_escalations: int
    active_incidents: int


def _posture(scenario: Scenario) -> OperationalPosture:
    timers = scenario.sla_wla
    sla = assess_sla_wla(
        int(timers["elapsed_minutes"]),
        int(timers["customer_target_minutes"]),
        bool(timers["l1_breached"]),
    )
    patch_data = scenario.patch
    patch = assess_patch_readiness(
        bool(patch_data["rollback_validated"]),
        bool(patch_data["degraded_node"]),
        bool(patch_data["vendor_coverage_confirmed"]),
        bool(patch_data["backup_fresh"]),
    )
    configuration = assess_configuration(
        str(scenario.configuration["approved_target"]),
        dict(scenario.configuration["observed"]),
        str(scenario.configuration["cmdb_state"]),
    )
    problem_data = scenario.problem
    problem = detect_problem_pattern(
        int(problem_data["incident_count"]),
        int(problem_data["average_restoration_minutes"]),
        float(problem_data["engineer_hours_monthly"]),
        str(problem_data["signature"]),
    )
    settled = {"within target", "not engaged"}
    wla_risks = sum(
        str(timers[key]).strip().lower() not in settled for key in ("l1_status", "l2_status", "vendor_status")
    )
    return OperationalPosture(
        sla=sla,
        patch=patch,
        configuration=configuration,
        problem=problem,
        wla_risks=wla_risks,
        vendor_escalations=1 if bool(timers["vendor_engaged"]) else 0,
        active_incidents=1 if bool(scenario.incident["declared"]) else 0,
    )


def _context() -> tuple[Settings, StateRepository, Scenario, Assessment]:
    settings: Settings = st.session_state.app_settings
    repository: StateRepository = st.session_state.repository
    scenario = get_scenario(str(st.session_state.get("scenario_id", "SCN-003")))
    return settings, repository, scenario, assess_scenario(scenario)


def _header(title: str, settings: Settings) -> None:
    st.title(title)
    render_brand(
        settings.app_mode.value.replace("_", " ").title(),
        (
            f"Ready · {settings.llm_model} · manual synthetic calls"
            if settings.external_llm_ready
            else "Disabled / offline"
        ),
    )


def _queue_rows(
    scenario: Scenario,
    assessment: Assessment,
    posture: OperationalPosture,
) -> list[dict[str, str]]:
    """Priority queue derived from the scenario, not from fixed demonstration text."""
    if assessment.service_impact is ServiceImpact.CONFIRMED:
        change_severity, change_status = "Critical", "Open"
    elif assessment.service_impact is ServiceImpact.UNCERTAIN:
        change_severity, change_status = "Major", "At risk"
    else:
        change_severity, change_status = "Warning", "Observation"

    rows = [
        {
            "priority": "P1",
            "record": scenario.change.change_id,
            "severity": change_severity,
            "domain": scenario.change.domain,
            "service": scenario.services[0],
            "status": change_status,
            "condition": assessment.classification,
            "recommended_control": _readable(assessment.recommended_action.value),
            "owner": assessment.required_approver,
        }
    ]
    if posture.problem.problem_record_recommended:
        rows.append(
            {
                "priority": "P2",
                "record": "PRB-SYN-014",
                "severity": "Major",
                "domain": "Core / Database",
                "service": "Standing problem record",
                "status": "Open",
                "condition": f"{posture.problem.incident_count} recurring incidents in 30 days",
                "recommended_control": posture.problem.recommendation[0],
                "owner": "Problem Manager",
            }
        )
    if posture.patch.blockers:
        rows.append(
            {
                "priority": "P2",
                "record": "PATCH-SYN-432",
                "severity": "Warning",
                "domain": "Cloud Infrastructure",
                "service": "Standing readiness item",
                "status": "At risk",
                "condition": f"Readiness score {posture.patch.score} — {posture.patch.decision}",
                "recommended_control": f"Resolve {len(posture.patch.blockers)} hard blocker(s)",
                "owner": "Change Approver",
            }
        )
    return rows


def _clear_filters() -> None:
    for key in FILTER_KEYS:
        st.session_state[key] = []


def _render_filters(rows: Sequence[dict[str, str]], scenario: Scenario) -> list[dict[str, str]]:
    """Operational filters that actually reduce the queue below them."""
    with st.expander("Operational filters", expanded=False):
        columns = st.columns(5)
        severity = columns[0].multiselect(
            "Severity",
            sorted({row["severity"] for row in rows}),
            key=FILTER_KEYS[0],
            help="Filter priority items by synthetic severity.",
        )
        domain = columns[1].multiselect(
            "Domain",
            sorted({row["domain"] for row in rows}),
            key=FILTER_KEYS[1],
            help="Filter by responsible operational domain.",
        )
        service = columns[2].multiselect(
            "Service",
            sorted({row["service"] for row in rows}),
            key=FILTER_KEYS[2],
            help="Filter by affected service.",
        )
        status = columns[3].multiselect(
            "Status",
            sorted({row["status"] for row in rows}),
            key=FILTER_KEYS[3],
            help="Filter by operational state.",
        )
        columns[4].text_input("Scenario", value=scenario.short_name, disabled=True)
        st.button("Reset Filters", on_click=_clear_filters, help="Clear overview-only filters.")

    return [
        row
        for row in rows
        if (not severity or row["severity"] in severity)
        and (not domain or row["domain"] in domain)
        and (not service or row["service"] in service)
        and (not status or row["status"] in status)
    ]


def _render_queue(rows: Sequence[dict[str, str]], total: int) -> None:
    st.caption(f"Showing {len(rows)} of {total} synthetic operational records.")
    if not rows:
        st.info("No operational records match the selected filters.")
        return
    visible_columns = [
        "priority",
        "record",
        "severity",
        "domain",
        "status",
        "condition",
        "recommended_control",
        "owner",
    ]
    event = st.dataframe(
        pd.DataFrame(rows)[visible_columns],
        width="stretch",
        hide_index=True,
        height=_table_height(len(rows)),
        column_config=dataframe_config(
            {
                "priority": "Synthetic operational priority.",
                "record": "Selectable synthetic record identifier.",
                "severity": "Synthetic severity used by the filters above.",
                "domain": "Responsible operational domain.",
                "status": "Current synthetic operational state.",
                "condition": "Evidence-derived condition.",
                "recommended_control": "Next governed operational step.",
                "owner": "Accountable simulated role.",
            }
        ),
        on_select="rerun",
        selection_mode="single-row",
        key="queue_selection",
    )
    selected: list[int] = list(getattr(event, "selection", {}).get("rows", []))
    if not selected or selected[0] >= len(rows):
        st.caption("Select a row to open its synthetic record detail.")
        return
    record = rows[selected[0]]
    with st.container(border=True):
        st.markdown(f"**Selected record · {record['record']}**")
        detail = st.columns(4)
        detail[0].markdown(f"**Priority**  \n{record['priority']}")
        detail[1].markdown(f"**Severity**  \n{record['severity']}")
        detail[2].markdown(f"**Status**  \n{record['status']}")
        detail[3].markdown(f"**Accountable owner**  \n{record['owner']}")
        st.markdown(f"**Domain:** {record['domain']} · **Service:** {record['service']}")
        st.markdown(f"**Condition:** {record['condition']}")
        st.markdown(f"**Recommended control:** {record['recommended_control']}")
        st.caption("Synthetic record detail only. No live record was opened and no action was taken.")


def _render_integration_readiness(scenario: Scenario) -> None:
    snapshots = fetch_integration_snapshots(scenario)
    render_section_header("Data Sources & Integration Readiness", "integration_readiness")
    st.caption(
        "Scenario-backed synthetic records shown through production-shaped read contracts. "
        "All external connections remain disabled."
    )

    status = st.columns(3)
    status[0].metric(
        "Source Contracts",
        len(snapshots),
        help="Eight read-only source contracts are represented by synthetic adapters.",
    )
    status[1].metric(
        "Live Connections",
        0,
        help="This prototype has no connection to an OSS, ticketing platform, CMDB, or supplier system.",
    )
    status[2].metric(
        "External Data Transfer",
        "No",
        help="Safe Demo Mode keeps all scenario records inside the application.",
    )

    st.markdown("**Simulated target processing path**")
    st.code(
        "Synthetic OSS / PM / Alarms / Logs / Tickets\n"
        "  → Read-only Adapter Contracts\n"
        "  → Deterministic Rules & Guardrails\n"
        "  → Evidence Package + Synthetic RAG Context\n"
        "  → Optional Enterprise LLM Explanation\n"
        "  → Human Review & Approval",
        language=None,
    )
    st.caption(
        "The future live integration replaces the synthetic adapter backends; "
        "the downstream assessment, retrieval, AI, and approval contracts stay unchanged."
    )

    summary_rows = [snapshot.summary_row() for snapshot in snapshots]
    st.dataframe(
        pd.DataFrame(summary_rows),
        hide_index=True,
        width="stretch",
        height=_table_height(len(summary_rows)),
        column_config=dataframe_config(
            {
                "source": "Future production source represented by this adapter contract.",
                "domain": "Operational data supplied by the source.",
                "connection": "External connection state; always Not connected in this prototype.",
                "contract": "Implementation readiness of the read-only interface boundary.",
                "data_state": "Scenario-specific state demonstrated by the synthetic records.",
                "freshness": "Simulated source cadence, not a real collection timestamp.",
                "synthetic_records": "Deterministic records or KPI points available for this scenario.",
                "mode": "Explicit synthetic-data classification.",
            }
        ),
    )

    selected_name = st.selectbox(
        "Inspect a synthetic source",
        [snapshot.source_name for snapshot in snapshots],
        key=f"integration_source_{scenario.scenario_id}",
        help="Preview production-shaped fictional records behind one source contract.",
    )
    selected: SourceSnapshot = next(snapshot for snapshot in snapshots if snapshot.source_name == selected_name)
    with st.expander(f"Synthetic record preview · {selected.source_name}", expanded=False):
        st.caption(
            f"Reference: {selected.reference} · Connection: {selected.connection_status} · "
            f"Contract: {selected.contract_status}"
        )
        st.dataframe(
            pd.DataFrame(selected.records),
            hide_index=True,
            width="stretch",
            height=_table_height(len(selected.records)),
        )
        st.caption("Fictional sample records only. No external system was queried.")


def overview_page() -> None:
    settings, repository, scenario, assessment = _context()
    _header("NOC Command Overview", settings)
    render_operational_guidance(OPERATIONAL_GUIDANCE["overview"])

    posture = _posture(scenario)
    timers = scenario.sla_wla
    incident = scenario.incident
    rows = _queue_rows(scenario, assessment, posture)
    visible_rows = _render_filters(rows, scenario)

    metric_row = st.columns(6)
    with metric_row[0]:
        render_metric_with_help(
            "Active Incidents",
            posture.active_incidents,
            "active_incidents",
            delta=str(incident["severity"]) if posture.active_incidents else None,
            delta_color="inverse",
        )
    with metric_row[1]:
        render_metric_with_help("Changes in Progress", 1, "changes_in_progress")
    with metric_row[2]:
        impacted = len(scenario.services) if assessment.service_impact is ServiceImpact.CONFIRMED else 0
        render_metric_with_help("Impacted Services", impacted, "customer_impact")
    with metric_row[3]:
        render_metric_with_help(
            "SLA Risks",
            1 if posture.sla.escalation_required else 0,
            "sla_remaining",
            delta=(f"{posture.sla.remaining_minutes} min left" if posture.sla.escalation_required else None),
            delta_color="inverse",
        )
    with metric_row[4]:
        render_metric_with_help(
            "WLA Risks",
            posture.wla_risks,
            "wla_status",
            delta=(f"L1 {_short_status(str(timers['l1_status']))}" if posture.wla_risks else None),
            delta_color="inverse",
        )
    with metric_row[5]:
        critical = sum(item["severity"] == "Critical" for item in scenario.alarms)
        render_metric_with_help("Critical Alarms", critical, "critical_alarms")

    quality = assess_data_quality(scenario)
    secondary = st.columns(6)
    with secondary[0]:
        render_metric_with_help("Data Quality", f"{quality.score:.0f}/100", "data_quality_score")
    with secondary[1]:
        render_metric_with_help("Telemetry Freshness", quality.status.value.title(), "telemetry_freshness")
    with secondary[2]:
        render_metric_with_help("Automation", "Read-only", "automation_coverage")
    with secondary[3]:
        render_metric_with_help(
            "Problem Records",
            1 if posture.problem.problem_record_recommended else 0,
            "problem_record",
        )
    with secondary[4]:
        render_metric_with_help("Vendor Escalations", posture.vendor_escalations, "vendor_escalation_pack")
    with secondary[5]:
        render_metric_with_help("Readiness Alerts", len(posture.patch.blockers), "patch_readiness_score")

    render_section_header("Priority Operational Queue", "service_impact")
    _render_queue(visible_rows, len(rows))

    left, right = st.columns([3, 2])
    with left:
        render_section_header(
            "Service Health",
            "service_health",
            guidance_note=OPERATIONAL_GUIDANCE["reachability"],
        )
        service_rows = [
            {
                "signal": _readable(item.signal),
                "value": _evidence_value(item.value),
                "evidence_id": item.evidence_id,
                "interpretation": item.supports or _readable(item.kind),
            }
            for item in scenario.evidence
        ]
        st.dataframe(
            pd.DataFrame(service_rows),
            hide_index=True,
            width="stretch",
            height=_table_height(len(service_rows)),
        )
    with right:
        render_section_header("SLA / WLA Exposure", "sla_remaining")
        render_status_with_help(
            "Customer SLA remaining",
            _clock(posture.sla.remaining_minutes),
            "sla_remaining",
            "risk" if posture.sla.escalation_required else "",
        )
        render_status_with_help(
            "L1 validation WLA",
            str(timers["l1_status"]),
            "wla_status",
            "critical" if bool(timers["l1_breached"]) else "",
        )
        render_status_with_help(
            "Vendor response",
            str(timers["vendor_status"]),
            "vendor_response",
            "risk" if bool(timers["vendor_engaged"]) else "",
        )

    _render_integration_readiness(scenario)

    render_section_header("Recent Human Decisions", "audit_trail")
    records = repository.list_audit(ensure_session())
    if records:
        audit_rows = [
            {
                "sequence": record.sequence,
                "timestamp": record.timestamp,
                "role": record.user_role,
                "action": _readable(record.selected_action),
                "status": record.approval_status,
            }
            for record in records[-8:]
        ]
        st.dataframe(
            pd.DataFrame(audit_rows),
            hide_index=True,
            width="stretch",
            height=_table_height(len(audit_rows)),
        )
    else:
        st.caption("No human decisions recorded in this session yet.")
    render_calculation_details(
        "Overview assessment",
        {
            "data_quality": quality.model_dump(),
            "assessment": assessment.model_dump(mode="json"),
            "sla": posture.sla.model_dump(),
            "patch": posture.patch.model_dump(),
        },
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
            st.dataframe(
                pd.DataFrame(scenario.alarms),
                hide_index=True,
                width="stretch",
                height=_table_height(len(scenario.alarms)),
            )
            st.markdown("**Logs**")
            st.dataframe(
                pd.DataFrame(scenario.logs),
                hide_index=True,
                width="stretch",
                height=_table_height(len(scenario.logs)),
            )
        with right:
            st.markdown("**Mandatory evidence**")
            evidence_rows = [
                {
                    "evidence": _readable(item),
                    "status": "Present" if item in scenario.present_evidence else "Missing",
                }
                for item in scenario.mandatory_evidence
            ]
            st.dataframe(
                pd.DataFrame(evidence_rows),
                hide_index=True,
                width="stretch",
                height=_table_height(len(evidence_rows)),
            )
            st.markdown("**Contradictory evidence**")
            if assessment.contradictory_evidence:
                for item in assessment.contradictory_evidence:
                    st.markdown(f"- {item}")
            else:
                st.markdown("None recorded for this scenario.")
    with telemetry_tab:
        quality = assess_data_quality(scenario)
        render_status_with_help(
            "Data quality",
            f"{quality.score:.1f}/100 · {quality.status.value.title()}",
            "data_quality_score",
            "risk" if quality.status.value != "healthy" else "",
        )
        finding_rows = [item.model_dump() for item in findings.values()]
        st.dataframe(
            pd.DataFrame(finding_rows),
            hide_index=True,
            width="stretch",
            height=_table_height(len(finding_rows)),
        )
    with control_tab:
        st.markdown("**Rollback guardrails**")
        st.write("Registration Success ≥ 95% · Diameter Timeout ≤ 2%")
        st.markdown("**Deterministic rule matches**")
        for rule in assessment.rule_matches:
            st.code(rule)

    rag_context = retrieve_rag_context(assessment, scenario)
    render_section_header("Evidence Package + RAG Context", "rag_context")
    st.caption(rag_context.data_boundary)
    rag_rows = [
        {
            "knowledge_id": item.document_id,
            "source": item.title,
            "type": item.document_type,
            "version": item.version,
            "relevance": f"{item.relevance_score:.0%}",
            "matched_terms": ", ".join(item.matched_terms),
            "retrieved_excerpt": item.excerpt,
        }
        for item in rag_context.items
    ]
    st.dataframe(
        pd.DataFrame(rag_rows),
        hide_index=True,
        width="stretch",
        height=_table_height(len(rag_rows)),
        column_config=dataframe_config(
            {
                "knowledge_id": "Synthetic approved knowledge reference supplied to the explanation layer.",
                "source": "Runbook or standard selected by deterministic retrieval.",
                "type": "Operational knowledge category.",
                "version": "Synthetic approved document version.",
                "relevance": "Reproducible lexical and metadata match score.",
                "matched_terms": "Terms shared with the governed assessment query.",
                "retrieved_excerpt": "Bounded synthetic passage supplied as RAG context.",
            }
        ),
    )

    render_section_header(
        "Explainable Recommendation",
        "ai_recommendation",
        guidance_note=OPERATIONAL_GUIDANCE["independent_signals"],
    )
    explanation_key = f"explanation_{scenario.scenario_id}_{settings.app_mode.value}"
    if "llm_budget" not in st.session_state:
        st.session_state.llm_budget = CallBudget(settings.max_llm_calls_per_session)
    if explanation_key not in st.session_state:
        st.session_state[explanation_key] = OfflineExplanationProvider().explain(assessment, scenario)
    if settings.external_llm_ready:
        server_budget: CallBudget | None = st.session_state.get("llm_server_budget")
        session_budget: CallBudget = st.session_state.llm_budget
        remaining = min(
            session_budget.remaining,
            server_budget.remaining if server_budget is not None else session_budget.remaining,
        )
        st.caption(
            f"Live AI: {settings.llm_model} · manual and synthetic-context only · "
            f"{remaining} call(s) available for this guarded demo session."
        )
        if st.button(
            "Generate Live AI Explanation",
            key=f"generate_live_explanation_{scenario.scenario_id}",
            disabled=remaining == 0,
            help="Send the deterministic synthetic assessment to the configured server-side OpenAI model.",
        ):
            with st.spinner("Generating a bounded external explanation..."):
                st.session_state[explanation_key] = explain_with_fallback(
                    settings,
                    assessment,
                    scenario,
                    session_budget,
                    server_budget,
                    ensure_session(),
                    rag_context,
                )
            if st.session_state[explanation_key].external_model_used:
                st.success("Live AI explanation generated. The deterministic decision was not changed.")
            else:
                st.warning("The external provider failed safely; the local deterministic explanation remains.")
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
        knowledge_ids: list[str] = getattr(explanation, "knowledge_ids", [])
        st.caption(
            "RAG references: " + (", ".join(knowledge_ids) if knowledge_ids else "Not available in this session")
        )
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
            st.error("Missing: " + _joined(_readable(item) for item in assessment.missing_evidence))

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
        "Accept New Baseline": Action.ACCEPT_NEW_BASELINE,
        "Continue Observation": Action.CONTINUE_OBSERVATION,
        "Escalate": Action.ESCALATE,
        "Initiate Approved Rollback": Action.INITIATE_APPROVED_ROLLBACK,
        "Reject Closure Due to Missing Evidence": Action.REJECT_CLOSURE,
    }
    recommended_label = next(
        (label for label, action in action_labels.items() if action == assessment.recommended_action),
        "Continue Observation",
    )
    with st.form("human_decision_form"):
        selected_label = st.selectbox(
            "Controlled action",
            list(action_labels),
            index=list(action_labels).index(recommended_label),
            help=(
                "Records a governed simulated state transition. Required role and preconditions "
                "are validated; no live action is available."
            ),
        )
        selected = action_labels[selected_label]
        st.caption(
            f"Deterministic recommendation: {recommended_label} · "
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
    posture = _posture(scenario)
    incident_tab, problem_tab, vendor_tab = st.tabs(
        ["Incident Management", "Problem Intelligence", "Vendor Escalation"]
    )
    with incident_tab:
        render_section_header("Major Incident Control", "incident_severity")
        incident = scenario.incident
        declared = bool(incident["declared"])
        metrics = st.columns(5)
        with metrics[0]:
            render_metric_with_help("Incident", str(incident["incident_id"]), "active_incidents")
        with metrics[1]:
            render_metric_with_help("Severity", str(incident["severity"]), "incident_severity")
        with metrics[2]:
            render_metric_with_help("MTTD", f"{incident['mttd_minutes']} min", "mttd")
        with metrics[3]:
            render_metric_with_help("MTTA", f"{incident['mtta_minutes']} min", "mtta")
        with metrics[4]:
            elapsed = int(incident["current_mttr_minutes"])
            render_metric_with_help("Current MTTR", f"{elapsed} min" if elapsed else "—", "mttr")
        st.write(
            f"**Incident status:** {incident['status']}  \n"
            f"**Customer impact:** {_readable(assessment.service_impact.value)}  \n"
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
        if not declared:
            st.info(
                "No Major Incident is warranted for this scenario: the deterministic assessment is "
                f"'{assessment.classification}'. Declaring one anyway is still recorded in the audit."
            )
        default_rationale = (
            "Confirmed customer impact requires coordinated command and communications."
            if declared
            else f"Declaring for coordination only; deterministic assessment is '{assessment.classification}'."
        )
        with st.form("major_incident_form"):
            rationale = st.text_area(
                "Major Incident rationale",
                value=default_rationale,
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
        result = posture.problem
        cols = st.columns(4)
        cols[0].metric("Incidents / 30 days", result.incident_count, help=get_h("problem_record"))
        cols[1].metric(
            "Average restoration",
            f"{problem['average_restoration_minutes']} min",
            help=get_h("mttr"),
        )
        cols[2].metric(
            "Engineer effort",
            f"{problem['engineer_hours_monthly']} h/month",
            help=get_h("engineer_hours_released"),
        )
        cols[3].metric("Problem priority", result.priority, help=get_h("problem_record"))
        st.info(" → ".join(result.recommendation))
        st.write(
            f"**Common signature:** {problem['signature']}  \n"
            f"**Affected resources:** {', '.join(problem['resources'])}  \n"
            f"**Known error match:** {problem['known_error_match']}  \n"
            f"**Recurring workaround:** {problem['workaround']}  \n"
            f"**Corrective owner / due:** {problem['corrective_owner']} / {problem['due_date']}  \n"
            f"**Recurrence after closure:** {problem['recurrence_after_closure']}  \n"
            f"**Suspected product defect:** {_yes_no(problem['suspected_product_defect'])}"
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
        timers = scenario.sla_wla
        vendor_rows = [
            ("Business impact", assessment.classification),
            ("Affected services", ", ".join(scenario.services)),
            ("Affected regions", ", ".join(scenario.incident["affected_regions"])),
            ("Severity", assessment.severity),
            ("SLA exposure", f"{posture.sla.remaining_minutes} minutes remaining · {posture.sla.risk}"),
            ("Recent change", scenario.change.change_id),
            ("Software / configuration", _versions(dict(scenario.configuration["observed"]))),
            ("Troubleshooting", "Pre-check, post-check, KPI and synthetic-test correlation"),
            ("Workaround", str(scenario.incident["workaround"])),
            ("Requested action", "Analyze evidence and propose next diagnostics"),
            ("Required response", f"Per vendor WLA; {str(timers['vendor_status']).lower()}"),
            ("Named owner", "Vendor Manager"),
            ("Acknowledgment / defect / ETA", "Pending / Not assigned / Pending"),
            ("Escalation level", "Duty Manager"),
            ("Missing evidence", _joined(_readable(item) for item in assessment.missing_evidence)),
        ]
        st.dataframe(
            pd.DataFrame(vendor_rows, columns=["field", "value"]),
            hide_index=True,
            width="stretch",
            height=_table_height(len(vendor_rows)),
        )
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
    posture = _posture(scenario)
    timers = scenario.sla_wla

    render_section_header("SLA and WLA Control", "sla_remaining")
    sla = posture.sla
    sla_cols = st.columns(6)
    sla_cols[0].metric("Customer target", _duration(sla.target_minutes), help=get_h("sla_remaining"))
    sla_cols[1].metric("Elapsed", _duration(sla.elapsed_minutes), help=get_h("sla_remaining"))
    sla_cols[2].metric("Remaining", _duration(sla.remaining_minutes), help=get_h("sla_remaining"))
    with sla_cols[3]:
        render_status_with_help(
            "L1 WLA",
            _short_status(str(timers["l1_status"])),
            "wla_status",
            "critical" if bool(timers["l1_breached"]) else "",
        )
    with sla_cols[4]:
        render_status_with_help("L2 WLA", _short_status(str(timers["l2_status"])), "wla_status")
    with sla_cols[5]:
        render_status_with_help(
            "Vendor",
            _short_status(str(timers["vendor_status"])),
            "vendor_response",
            "risk" if bool(timers["vendor_engaged"]) else "",
        )
    st.caption(
        f"L1 · {timers['l1_status']} — L2 · {timers['l2_status']} — Vendor · {timers['vendor_status']}. "
        f"Customer timer risk: {sla.risk}."
    )
    if sla.escalation_required:
        st.warning(f"{sla.recommendation}. Owner: Operations Manager. Deadline: before SLA expiry.")
    else:
        st.success(f"{sla.recommendation}. No escalation is required while timers stay within target.")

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
        pd.DataFrame([(control, _yes_no(status)) for control, status in security_rows], columns=["control", "status"]),
        hide_index=True,
        width="stretch",
        height=_table_height(len(security_rows)),
    )
    st.caption("Any critical security violation blocks simulated execution or closure.")

    render_section_header("Configuration Compliance", "configuration_drift")
    configuration = posture.configuration
    config_cols = st.columns(4)
    config_cols[0].metric(
        "Approved target",
        str(scenario.configuration["approved_target"]),
        help=get_h("software_version"),
    )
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
    st.markdown(f"**Observed versions:** {_versions(dict(scenario.configuration['observed']))}")
    st.markdown(f"**Drifted resources:** {_joined(configuration.drifted_resources)}")
    st.info(" → ".join(configuration.recommendation))

    render_section_header("Patch and Upgrade Readiness", "patch_readiness_score")
    patch_data = scenario.patch
    patch = posture.patch
    patch_cols = st.columns(4)
    patch_cols[0].metric(
        "Current → target",
        f"{patch_data['current_version']} → {patch_data['target_version']}",
        help=get_h("software_version"),
    )
    patch_cols[1].metric("Readiness score", f"{patch.score}/100", help=get_h("patch_readiness_score"))
    patch_cols[2].metric("Decision", patch.decision, help=get_h("patch_readiness_score"))
    patch_cols[3].metric("Blocking issues", len(patch.blockers), help=get_h("mandatory_evidence"))
    readiness_rows = [
        ("Compatibility", patch_data["compatibility"]),
        ("Security urgency", patch_data["security_urgency"]),
        ("Backup readiness", patch_data["backup_readiness"]),
        ("Cluster redundancy", patch_data["cluster_redundancy"]),
        ("Capacity during upgrade", patch_data["capacity_during_upgrade"]),
        ("Rollback package", patch_data["rollback_package"]),
        ("Vendor coverage", patch_data["vendor_coverage"]),
        ("Maintenance window", patch_data["maintenance_window"]),
        ("Known defects", _joined(patch_data["known_defects"])),
        ("Test evidence", patch_data["test_evidence"]),
    ]
    st.dataframe(
        pd.DataFrame(readiness_rows, columns=["control", "synthetic_result"]),
        hide_index=True,
        width="stretch",
        height=_table_height(len(readiness_rows)),
    )
    for blocker in patch.blockers:
        st.error(blocker)
    if not patch.blockers:
        st.success("No hard blockers: the synthetic upgrade prerequisites are satisfied.")
    render_calculation_details(
        "Readiness controls",
        {
            "patch_formula": "100 − 10 rollback − 8 degraded node − 7 vendor − 7 backup",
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
    transactions = int(automation["monthly_transactions"])
    manual_minutes = int(automation["manual_minutes_per_transaction"])
    coverage = int(automation["automation_coverage_percent"])
    value = calculate_automation_value(transactions, manual_minutes, coverage)
    metrics = st.columns(5)
    metrics[0].metric("Monthly changes", transactions, help="Demonstration transaction volume assumption.")
    metrics[1].metric(
        "Manual effort (min/change)",
        manual_minutes,
        help="Demonstration handling-time assumption.",
    )
    metrics[2].metric(
        "Manual capacity (h/month)",
        f"{value.manual_engineer_hours:.0f}",
        help=get_h("engineer_hours_released"),
    )
    metrics[3].metric("Automation coverage", f"{coverage}%", help=get_h("automation_coverage"))
    metrics[4].metric(
        "Hours released (h/month)",
        f"≈{value.engineer_hours_released:.0f}",
        help=get_h("engineer_hours_released"),
    )

    render_section_header("Automation Backlog and Prioritization", "automation_backlog")
    backlog = [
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
    st.dataframe(
        pd.DataFrame(backlog),
        hide_index=True,
        width="stretch",
        height=_table_height(len(backlog)),
    )

    render_section_header("Outcome Measurement", "engineer_hours_released")
    outcome_rows = [
        (
            "Manual touches reduced",
            f"{value.manual_touches_reduced:.0f} per month",
            "Workflow event count",
        ),
        (
            "Engineer-hours released",
            f"≈{value.engineer_hours_released:.0f} per month",
            "Time study × eligible volume",
        ),
        (
            "Expected MTTR contribution",
            f"{automation['expected_mttr_contribution_minutes']} minutes",
            "Before/after incident cohort",
        ),
        ("Audit improvement", str(automation["audit_improvement"]), "Evidence completeness rate"),
        ("SLA risk reduction", str(automation["sla_risk_reduction"]), "At-risk minutes by incident"),
        ("Automation success", "Not yet measured", "Completed evidence runs / attempted runs"),
        (
            "Repeat incidents",
            f"{scenario.problem['incident_count']} baseline cases",
            "Recurring signature count",
        ),
    ]
    st.dataframe(
        pd.DataFrame(outcome_rows, columns=["measure", "demonstration_assumption", "measurement_method"]),
        hide_index=True,
        width="stretch",
        height=_table_height(len(outcome_rows)),
    )
    control_cols = st.columns(4)
    control_cols[0].metric("Implementation complexity", str(automation["complexity"]), help="Delivery effort.")
    control_cols[1].metric(
        "Operational risk",
        str(automation["operational_risk"]).split(" with ")[0],
        help=f"{automation['operational_risk']} · {get_h('operational_risk')}",
    )
    control_cols[2].metric("Reversibility", str(automation["reversibility"]), help=get_h("reversibility"))
    control_cols[3].metric("Data readiness", str(automation["data_readiness"]), help="Evidence availability.")
    st.caption(f"Operational risk detail: {automation['operational_risk']}.")
    st.info(
        f"Recommended automation phase: **{automation['recommended_phase']}**. "
        "Human approval remains mandatory for operational conclusions and actions."
    )
    render_calculation_details(
        "Transformation assumptions",
        {
            "formula": (
                f"{transactions} × {manual_minutes} minutes ÷ 60 = {value.manual_engineer_hours:.1f} hours; "
                f"{value.manual_engineer_hours:.1f} × {coverage}% = {value.engineer_hours_released:.1f} hours"
            ),
            "calculated": value.model_dump(),
            "measurement_boundary": "Read-only evidence automation; no live execution",
        },
    )


def get_h(key: str) -> str:
    from noc_assurance.ui.hints import get_hint

    return get_hint(key).short
