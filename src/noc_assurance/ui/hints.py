"""Centralized contextual help registry for every operational concept."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Hint:
    short: str
    detail: str
    relevance: str
    calculation: str
    healthy: str
    risk: str
    synthetic: bool = True

    def guidance_text(self) -> str:
        return f"{self.detail} Operational relevance: {self.relevance} Healthy: {self.healthy} Risk: {self.risk}"


def _hint(
    short: str,
    detail: str,
    relevance: str,
    calculation: str = "Direct synthetic field or deterministic rule output.",
    healthy: str = "Within the approved threshold or control.",
    risk: str = "Outside the guardrail, incomplete, or awaiting control.",
    *,
    synthetic: bool = True,
) -> Hint:
    return Hint(short, detail, relevance, calculation, healthy, risk, synthetic)


HINTS: dict[str, Hint] = {
    "active_incidents": _hint(
        "Open simulated incidents requiring coordination.",
        "Count of incidents not restored or closed in the selected synthetic scenario.",
        "Prioritizes Incident Command and resource allocation.",
        "Count of incident records with an active status.",
        "Zero customer-impacting incidents.",
        "Major incidents or increasing count require command focus.",
    ),
    "changes_in_progress": _hint(
        "Synthetic changes currently inside implementation or assurance.",
        "A change remains in progress until governed post-check and evidence controls complete.",
        "Surfaces change-related operational exposure.",
    ),
    "customer_impact": _hint(
        "Independent service-user indicators, not node health.",
        "Synthetic complaints and service-test outcomes represent customer-facing evidence.",
        "Confirms whether technical symptoms matter to service delivery.",
        "Complaint count plus synthetic service-test state.",
        "No complaints and successful tests.",
        "Increasing complaints or failed service tests.",
    ),
    "telemetry_freshness": _hint(
        "Age and continuity of the latest monitoring records.",
        "Fresh telemetry is required before treating absence of alarms as health.",
        "Separates an observability failure from service behavior.",
        "Timestamp gaps are compared with the eight-minute freshness limit.",
    ),
    "data_quality_score": _hint(
        "Calculated quality of the evidence stream from 0 to 100.",
        "The score exposes completeness, freshness, validity, uniqueness, ordering, and change-window coverage.",
        "Prevents high-confidence decisions from weak evidence.",
        "40% completeness, 20% freshness, 15% validity, 10% uniqueness, 5% ordering, 10% change-window coverage.",
        "95 or above.",
        "Below 95 is degraded; below 60 is failed.",
    ),
    "service_impact": _hint(
        "Deterministic assessment of customer-facing degradation.",
        "Impact requires independent service signals or a sufficiently critical guardrail—not reachability alone.",
        "Drives incident and rollback governance.",
        "Rule evaluation of service KPIs, synthetic tests, and customer indicators.",
    ),
    "change_correlation": _hint(
        "Strength of evidence linking degradation to the active change.",
        "Correlation combines temporal proximity, topology/scope match, and relevant KPI deviation.",
        "Supports rollback without claiming definitive root cause.",
        "35% temporal + 30% topology + 35% KPI relevance.",
        "Low when evidence does not align with the change.",
        "High at 0.75 or above.",
    ),
    "confidence_score": _hint(
        "Calculated confidence in the assessment—not an LLM opinion.",
        "Confidence exposes completeness, independence, agreement, topology, timing, "
        "quality, customer evidence, and contradictions.",
        "Communicates uncertainty honestly.",
        "Weighted component score minus 8% per retained contradiction, capped to [0,1].",
        "High with complete, independent, consistent evidence.",
        "Low with missing, contradictory, or poor-quality evidence.",
    ),
    "missing_rops": _hint(
        "Missing Result Output Period monitoring intervals.",
        "A missing ROP is an observability gap and does not itself prove service failure.",
        "Can trigger a monitoring-data incident rather than rollback.",
        "Expected five-minute timestamps minus observed timestamps.",
    ),
    "rolling_baseline": _hint(
        "Recent pre-change reference behavior.",
        "A robust baseline prevents a single spike from defining normal service.",
        "Provides the comparison point for post-change validation.",
        "Median of pre-change observations.",
    ),
    "median_absolute_deviation": _hint(
        "Robust measure of normal variation around the median.",
        "MAD remains interpretable and is less distorted by outliers than standard deviation.",
        "Shows whether a deviation is materially outside prior variability.",
        "Median of |value − pre-change median|.",
    ),
    "registration_success_rate": _hint(
        "Percentage of synthetic registration attempts completed successfully.",
        "Registration success is a direct service indicator even when nodes remain reachable.",
        "A key rollback guardrail in Scenario 3.",
        "Successful registrations divided by attempts × 100.",
        "At or above 95% guardrail.",
        "Below 95%; Scenario 3 falls near 84%.",
    ),
    "diameter_timeout_rate": _hint(
        "Percentage of synthetic Diameter transactions that time out.",
        "Timeout growth independently corroborates registration degradation.",
        "Strengthens service-impact and change-correlation assessment.",
        "Timed-out transactions divided by attempts × 100.",
        "At or below 2%.",
        "Above 2%; Scenario 3 rises near 2.6%.",
    ),
    "capacity_headroom": _hint(
        "Unused capacity remaining after traffic redistribution.",
        "A planned topology change is acceptable only if residual capacity is safe.",
        "Controls acceptance of a new operational baseline.",
        "100% minus busy-hour utilized capacity.",
        "Above 30%.",
        "30% or less requires capacity action.",
    ),
    "new_normal": _hint(
        "Validated post-change behavior caused by an approved topology change.",
        "A new normal is accepted only with stable service, sufficient capacity, and no customer impact.",
        "Avoids false incidents while preserving capacity governance.",
    ),
    "rollback_guardrail": _hint(
        "Pre-approved service boundary that can justify controlled rollback.",
        "A guardrail converts service evidence into a predictable governance decision.",
        "Prevents reliance on script success alone.",
        "Registration below 95% or Diameter timeout above 2% in Scenario 3.",
    ),
    "mandatory_evidence": _hint(
        "Evidence required before an action or closure can be approved.",
        "Missing pre-check, post-check, test, approval, or rollback evidence blocks unsafe closure.",
        "Protects auditability and customer trust.",
    ),
    "incident_severity": _hint(
        "Operational priority based on service and customer impact.",
        "Major severity activates command, communication, and escalation cadence.",
        "Aligns resources and SLA response.",
    ),
    "mttd": _hint(
        "Mean Time to Detect a service-affecting condition.",
        "Time from synthetic degradation onset to detection.",
        "Measures monitoring effectiveness.",
        "Detection timestamp minus degradation timestamp.",
    ),
    "mtta": _hint(
        "Mean Time to Acknowledge the detected incident.",
        "Time from detection to accountable team acknowledgment.",
        "Measures operational responsiveness.",
        "Acknowledgment timestamp minus detection timestamp.",
    ),
    "mttr": _hint(
        "Mean Time to Restore service.",
        "Elapsed time from incident start until verified restoration.",
        "Measures outcome, not transaction volume.",
        "Verified restoration timestamp minus incident start.",
    ),
    "sla_remaining": _hint(
        "Time before the customer restoration commitment expires.",
        "Remaining SLA makes escalation urgency visible.",
        "Drives management and vendor escalation.",
        "Customer target minutes minus elapsed minutes.",
        "More than 90 minutes with healthy work-level agreements.",
        "90 minutes or less, or already breached.",
    ),
    "wla_status": _hint(
        "Internal or supplier work-level target status.",
        "WLA breaches are early warnings before the customer SLA expires.",
        "Triggers tier and vendor escalation.",
    ),
    "problem_record": _hint(
        "Recurring pattern that should move from restoration to root-cause governance.",
        "Fourteen similar incidents in 30 days demonstrate accumulated operational debt.",
        "Triggers a Priority Problem Record and corrective ownership.",
    ),
    "recurring_incident_signature": _hint(
        "Normalized symptom shared across repeated incidents.",
        "The synthetic signature is a Diameter timeout after nightly database synchronization.",
        "Correlates recurrences without claiming root cause.",
    ),
    "vendor_escalation_pack": _hint(
        "Structured evidence sent to simulated vendor support.",
        "The pack contains impact, timeline, changes, versions, alarms, logs, actions, owner, and requested response.",
        "Reduces delay caused by incomplete escalation evidence.",
    ),
    "configuration_drift": _hint(
        "Difference between approved and observed configuration.",
        "Drift can conceal incomplete implementation and blocks closure until reconciled.",
        "Protects service consistency and audit readiness.",
        "Observed resource versions compared with approved target.",
        "Every resource matches the target.",
        "One or more resources differ.",
    ),
    "cmdb_reconciliation": _hint(
        "Comparison of observed state with the Configuration Management Database record.",
        "The CMDB must be updated only after observed state is validated.",
        "Prevents inaccurate operational inventory.",
    ),
    "patch_readiness_score": _hint(
        "Deterministic readiness score with hard blockers.",
        "Rollback, node health, vendor coverage, and backup age are evaluated explicitly.",
        "Prevents a numeric score from hiding unsafe conditions.",
        "Starts at 100; blockers deduct 10, 8, 7, and 7 points.",
        "80 or above with no blockers.",
        "Any hard blocker means Not Ready; the example scores 68.",
    ),
    "segregation_of_duties": _hint(
        "Requester and high-risk approver must be independent.",
        "A requester cannot authorize their own high-risk action.",
        "Prevents uncontrolled change and satisfies governance.",
    ),
    "audit_trail": _hint(
        "Append-only record of every approved or blocked decision.",
        "Each event preserves role, rationale, evidence, state, rules, blockers, and contemporaneous recommendation.",
        "Supports accountability and audit readiness.",
        "SQLite inserts protected by no-update and no-delete triggers.",
    ),
    "human_approval": _hint(
        "Accountable operator decision required before simulated state transition.",
        "The recommendation never approves itself and no network action is available.",
        "Preserves authority and customer trust.",
    ),
    "engineer_hours_released": _hint(
        "Demonstration estimate of manual effort made available for higher-value work.",
        "This is not headcount reduction or financial savings.",
        "Measures operational capacity released by evidence automation.",
        "Monthly volume × manual minutes ÷ 60 × automation coverage.",
    ),
    "automation_coverage": _hint(
        "Share of eligible transactions whose evidence steps can be automated.",
        "Coverage excludes approval and live execution.",
        "Frames a safe phased automation backlog.",
    ),
    "operational_risk": _hint(
        "Risk introduced if a use case behaves incorrectly.",
        "Read-only evidence collection has lower risk than execution.",
        "Determines automation phase and approval strength.",
    ),
    "reversibility": _hint(
        "Ease of reversing the automation's effect.",
        "Evidence generation is highly reversible; network configuration is not in scope.",
        "Prioritizes safe early automation.",
    ),
    "ai_recommendation": _hint(
        "Structured explanation of the deterministic recommendation.",
        "The explanation references exact Evidence IDs and cannot change safety rules.",
        "Speeds understanding while preserving accountability.",
        "Offline templates by default; optional validated external JSON.",
        "Consistent with rules and explicit about uncertainty.",
        "Missing evidence or model failure triggers deterministic fallback.",
    ),
    "rag_context": _hint(
        "Approved operational knowledge retrieved for the current assessment.",
        "A deterministic local retriever selects bounded passages from synthetic runbooks and standards.",
        "Simulates the governed RAG contract that can later point to an enterprise knowledge repository.",
        "Lexical and metadata matching with versioned Knowledge Document IDs.",
        "Relevant approved passages are cited and remain separate from measured evidence.",
        "Missing, unrelated, or unapproved knowledge must not influence the operational decision.",
    ),
    "deterministic_rule": _hint(
        "Version-controlled operational policy evaluated outside the UI.",
        "Rules make classifications repeatable and testable.",
        "Keeps the LLM out of final decision authority.",
    ),
    "external_llm_mode": _hint(
        "Optional server-side OpenAI-compatible explanation call.",
        "Only synthetic redacted context is sent; timeouts, retries, schema validation, and a session budget apply.",
        "Adds narrative flexibility without making the decision dependent on a model.",
        synthetic=False,
    ),
    "safe_demo_mode": _hint(
        "Public default with deterministic local logic and zero external calls.",
        "Safe Demo Mode requires no API key and keeps the core workflow reliable.",
        "Makes public deployment predictable and cost-free.",
        synthetic=False,
    ),
    "critical_alarms": _hint(
        "Critical synthetic alarms correlated with active service evidence.",
        "Alarm severity alone does not decide impact.",
        "Directs triage to corroborating signals.",
    ),
    "service_health": _hint(
        "Combined view of technical and customer-facing indicators.",
        "Reachability is displayed beside service success to expose contradictions.",
        "Avoids infrastructure-only health conclusions.",
    ),
    "statistical_findings": _hint(
        "Robust pre/post change calculations.",
        "Median, deviation, and MAD quantify the observed shift.",
        "Supplies interpretable evidence to deterministic rules.",
    ),
    "rule_matches": _hint(
        "Operational rules that matched this assessment.",
        "Rule identifiers link the outcome to governed policy.",
        "Makes the recommendation explainable and testable.",
    ),
    "confidence_breakdown": _hint(
        "Weighted inputs behind the displayed confidence.",
        "Components and penalties expose why certainty rises or falls.",
        "Prevents an opaque confidence number.",
    ),
    "operational_guidance": _hint(
        "Optional explanations of operational controls and evidence.",
        "Guidance is off by default and changes no assessment or system state.",
        "Provides additional product context without affecting decisions.",
        synthetic=False,
    ),
    "calculation_details": _hint(
        "Optional formulas, thresholds, inputs, and conflicts.",
        "Calculation Details changes the interface only.",
        "Allows deeper technical discussion on demand.",
        synthetic=False,
    ),
    "synthetic_data": _hint(
        "All operational records are generated for demonstration.",
        "Names, identifiers, KPIs, alarms, logs, and decisions are fictional.",
        "Prevents confusion with customer or vendor data.",
        synthetic=False,
    ),
    "integration_readiness": _hint(
        "Synthetic source contracts show how production integrations fit the design.",
        "Eight read-only adapters expose scenario-backed sample records while every "
        "external connection stays disabled.",
        "Demonstrates source mapping, freshness, and data-state handling without claiming a live integration.",
        "Adapter contract status plus deterministic records from the selected synthetic scenario.",
        "Contracts are defined, records are labelled Synthetic, and connection status is Not connected.",
        "A missing label or an apparent live-connection claim would violate the demonstration boundary.",
        synthetic=False,
    ),
    "external_data_transfer": _hint(
        "Whether synthetic context left the application server.",
        "Safe and offline modes always show No.",
        "Makes optional external processing visible.",
        synthetic=False,
    ),
    "change_risk": _hint(
        "Pre-change classification of potential service exposure.",
        "High-risk changes require stronger approval and rollback evidence.",
        "Controls governance depth.",
    ),
    "evidence_completeness": _hint(
        "Share of mandatory evidence currently present.",
        "Completeness affects confidence and can block closure.",
        "Prevents decisions from silently ignoring missing proof.",
        "Present mandatory items divided by required items.",
    ),
    "software_version": _hint(
        "Synthetic current or target resource software version.",
        "Version alignment supports patch and configuration decisions.",
        "Identifies drift and compatibility exposure.",
    ),
    "vendor_response": _hint(
        "Status of the simulated vendor acknowledgment and technical response.",
        "Pending response is tracked against a WLA.",
        "Drives vendor duty-manager escalation.",
    ),
    "automation_backlog": _hint(
        "Prioritized set of operational steps suitable for controlled automation.",
        "Evidence collection and validation precede execution use cases.",
        "Balances value, readiness, risk, and reversibility.",
    ),
}


MANDATORY_HINT_KEYS = {
    "active_incidents",
    "customer_impact",
    "telemetry_freshness",
    "data_quality_score",
    "service_impact",
    "change_correlation",
    "confidence_score",
    "missing_rops",
    "rolling_baseline",
    "median_absolute_deviation",
    "registration_success_rate",
    "diameter_timeout_rate",
    "capacity_headroom",
    "new_normal",
    "rollback_guardrail",
    "mandatory_evidence",
    "incident_severity",
    "mttd",
    "mtta",
    "mttr",
    "sla_remaining",
    "wla_status",
    "problem_record",
    "recurring_incident_signature",
    "vendor_escalation_pack",
    "configuration_drift",
    "cmdb_reconciliation",
    "patch_readiness_score",
    "segregation_of_duties",
    "audit_trail",
    "human_approval",
    "engineer_hours_released",
    "automation_coverage",
    "operational_risk",
    "reversibility",
    "ai_recommendation",
    "rag_context",
    "deterministic_rule",
    "external_llm_mode",
    "safe_demo_mode",
    "integration_readiness",
}


def get_hint(key: str) -> Hint:
    try:
        return HINTS[key]
    except KeyError as error:
        raise KeyError(f"Unknown contextual hint key: {key}") from error
