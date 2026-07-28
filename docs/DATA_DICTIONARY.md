# Synthetic Data Dictionary

| Entity | Important fields | Meaning |
|---|---|---|
| Scenario | `scenario_id`, expected classification/recommendation | Fixed-seed synthetic case |
| Change | ID, type, scope, services, resources, risk, window, pre/post state, rollback validation | Governed change context |
| KPI point | timestamp, metric, value, baseline, threshold, unit, Evidence ID, window position | Evidence-rich time-series observation |
| Evidence | ID, kind, signal, value, baseline, source | Independent observation referenced by decisions |
| Alarm / Log | synthetic ID, severity/level, text | Corroborating event and diagnostic context |
| Telemetry event | missing Result Output Period, recovery | Observability-quality event |
| Topology | source and target | Synthetic dependency and scope relationship |
| Incident | severity, customer impact, timers, workstreams, workaround, cadence | Incident command state |
| Problem | count, recurring signature, effort, owner, RCA questions | Recurrence and corrective-action assessment |
| SLA/WLA | target, elapsed, remaining, tier/vendor state | Escalation clock |
| Configuration | approved, observed, CMDB, reconciliation time | Drift and record accuracy |
| Patch | versions, backup, redundancy, capacity, rollback, vendor, tests, blockers | Upgrade readiness |
| Automation | volume, effort, coverage, released hours, readiness/risk | Demonstration assumptions in operational units |
| Security | approvals, allowlist, credentials check, segregation, audit, classification | Deterministic policy controls |
| Assessment | classification, impact, telemetry, correlation, confidence, recommendation, Evidence IDs | Rule-owned outcome |
| Audit | session, role, rationale, state transition, evidence, rules, blockers | Append-only decision record |

All timestamps, identifiers, names, metrics, alarms, logs, versions, and outcomes
are fictional demonstration data.
