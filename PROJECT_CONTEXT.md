# NOC Assurance Copilot — Project Context

## Product purpose

NOC Assurance Copilot is a synthetic telecom operations prototype that
demonstrates explainable change assurance, incident correlation, problem
detection, Service Level Agreement (SLA) and Work Level Agreement (WLA)
monitoring, configuration compliance, vendor escalation, and governed
AI-assisted operational recommendations.

## Generic operations problems

Network Operations teams must correlate alarms, logs, performance counters,
service tests, customer indicators, topology, change activity, and process timers.
Fragmented evidence can delay restoration, hide telemetry failures, weaken
post-change validation, produce incomplete supplier escalations, allow repeated
incidents to remain outside Problem Management, and reduce auditability.

The product shortens the path from weak signal to controlled decision while
keeping evidence, uncertainty, policy, and human accountability visible.

## Technical architecture

The application is a single Python 3.12 Streamlit process with typed Pydantic
models and five connected operational pages. Fixed-seed scenarios feed:

1. Data Quality Engine.
2. Interpretable Statistical Analytics.
3. Change Correlation Engine.
4. Deterministic Operational Rule Engine.
5. Calculated Confidence Engine.
6. Evidence package and deterministic synthetic knowledge retrieval.
7. Offline explanation renderer or optional bounded external provider.
8. Human approval and policy controls.
9. Session-isolated state and append-only SQLite audit.
10. In-memory PDF and structured evidence exports.

The deterministic engines own classification and recommended control. A language
model may explain an existing assessment but cannot change the result, confidence,
Evidence IDs, safety blockers, or historical audit.

## Synthetic-data policy

All resources, services, identifiers, performance values, alarms, logs, changes,
incidents, problem patterns, versions, timelines, and outcomes are fictional.
Seed `20260730` makes generated datasets reproducible. No live telecom,
customer, employee, supplier-portal, or internal platform data is permitted.

## Security restrictions

- No live network connection or network-command interface.
- No shell, SSH, vendor command line, arbitrary code, or autonomous remediation.
- No autonomous approval, incident closure, or change closure.
- Safe Demo and Offline modes make no external calls.
- Online explanation is opt-in, synthetic-only, bounded, server-side, and
  schema-validated with deterministic fallback. It is manually invoked and
  generates narrative fields only.
- Secrets remain outside source control and browser output.
- High-risk simulated actions require role, rationale, evidence, approval,
  rollback validation, and segregation of duties.
- Audit rows are protected against update and deletion through normal flows.

## Product capabilities

- NOC priority and service-health overview.
- Eight read-only synthetic source contracts with integration-readiness and record previews.
- Replaceable read-only RAG contract with versioned synthetic runbooks and cited excerpts.
- Change-window KPI comparison with robust baselines and guardrails.
- Telemetry-quality scoring and observability-degradation detection.
- Evidence-linked service-impact and change-correlation assessment.
- Controlled Incident, Problem, Change, and vendor workflows.
- SLA/WLA timer exposure and escalation recommendations.
- Configuration drift and record reconciliation.
- Patch and upgrade readiness with hard blockers.
- Operational automation value in non-financial units.
- Centralized contextual help, Operational Guidance, calculation details, and
  evidence-rich chart hover.
- PDF and structured exports with visible synthetic-data boundaries.

## Testing requirements

The quality gate covers deterministic outcomes, uncertainty, evidence linkage,
confidence, governance, segregation of duties, configuration and patch blockers,
SLA/WLA escalation, recurring problems, external-provider fallback, reports,
reproducibility, reset behavior, UI initialization, contextual hints, privacy,
Ruff, formatting, strict mypy, coverage, and Streamlit startup.

## Deployment requirements

The Linux-compatible entry point is `app.py`. Streamlit Community Cloud uses
repository `Sultan2800/NOC-Assurance-Copilot`, branch `main`, Python 3.12, and
Safe Demo Mode by default. Deployment secrets belong only in Streamlit secret
management. A clean-deployment check validates privacy, secrets, relative paths,
report generation, safe mode, and application startup.

## Known limitations

The system is a reference architecture using illustrative synthetic thresholds
and mock integration contracts. It is not a production Network Management,
IT Service Management, configuration, identity, or supplier platform.
Production adoption would require integration certification, security and data
governance, identity and least privilege, resilience, operational calibration,
model governance, formal validation, and customer approval.
