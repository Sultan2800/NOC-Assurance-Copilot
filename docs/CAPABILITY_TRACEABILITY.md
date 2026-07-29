# Product Capability Traceability

This matrix connects generic telecom operations capabilities to visible product
functions, deterministic controls, synthetic scenarios, tests, evidence exports,
and contextual-help keys.

| Operations capability | Product function | Engine or control | Scenario | Validation / evidence | Hint key |
|---|---|---|---|---|---|
| Integration Readiness | Eight source contracts, status, freshness, and record previews | Synthetic read adapters | All | Adapter and application tests | `integration_readiness` |
| Event Management | Alarm and change-window correlation | Correlation | 1, 3 | Core correlation tests; Change Pack | `critical_alarms` |
| Incident Management | Severity, timers, command, workstreams, restoration | Rules, SLA/WLA | 3 | Escalation tests; Incident Summary | `incident_severity` |
| Problem Management | Recurrence signature, effort, RCA questions, record recommendation | Problem detection | Supporting data | Problem tests and report | `problem_record` |
| Change Assurance | Pre/post evidence, KPI comparison, rule matches, approval | Core engines and governance | 1, 2, 3 | Core/governance suites; Change Pack | `change_correlation` |
| Service Impact | KPI, synthetic-test, and customer evidence | Deterministic rules | 1, 3 | Reachability/impact tests | `service_impact` |
| Telemetry Quality | Missing intervals, freshness, validity, duplicates, ordering | Data Quality | 1 | Quality-score tests | `data_quality_score` |
| Capacity Assurance | Headroom and busy-hour observation | New-normal rule | 2 | New-normal tests | `capacity_headroom` |
| Configuration Compliance | Approved/observed/record reconciliation | Configuration engine | Supporting data | Drift-block tests; Reconciliation Report | `configuration_drift` |
| SLA/WLA Monitoring | Customer, L1, L2, and vendor timers | SLA/WLA engine | 3 | Escalation tests | `sla_remaining`, `wla_status` |
| Vendor Escalation | Structured owned evidence package | Report generator | 3 | Required-field test; Vendor Pack | `vendor_escalation_pack` |
| Patch Readiness | Backup, redundancy, rollback, support, capacity, tests | Patch engine | Supporting data | Blocker tests; Patch Report | `patch_readiness_score` |
| Operational Automation | Read-only use-case prioritization and outcome units | Value engine | Supporting data | Value tests; Value Summary | `automation_coverage` |
| Human Control | Role, rationale, approval, segregation, rollback validation | Governance | All | Approved/blocked action tests | `human_approval` |
| Auditability | Immutable decision history with contemporaneous evidence | SQLite repository | All | Append-only tests; Audit Export | `audit_trail` |
| Knowledge Retrieval / RAG | Versioned synthetic runbooks, bounded excerpts, and Knowledge Document IDs | Deterministic lexical and metadata retriever | All | Retrieval determinism, bounds, and UI tests | `rag_context` |
| AI Explanation | Local explanation and manually invoked bounded `gpt-5-nano` narrative | Provider abstraction with governed local fields | All | Schema, budget, fallback, and network tests | `ai_recommendation` |
| Security and Privacy | No command path, secret exclusion, prohibited-content gate | Safety and privacy policy | All | Privacy/deployment tests | `safe_demo_mode` |
