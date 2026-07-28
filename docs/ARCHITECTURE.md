# Architecture

## System boundary

The prototype runs in one Streamlit process. This minimizes deployment and
runtime failure modes while retaining clean domain boundaries. The application
has no inbound operational integration and no outbound call unless Online LLM
Mode is explicitly and completely configured.

```text
Browser (interface and human input)
  │
  ▼
Streamlit UI — five pages, shared sidebar, contextual help
  │
  ├─ Synthetic scenario repository (fixed seed)
  ├─ Data Quality Engine
  ├─ Statistical Analytics Engine
  ├─ Change Correlation Engine
  ├─ Deterministic Rule Engine
  ├─ Calculated Confidence Engine
  │    └─ Explanation Provider
  │         ├─ Offline deterministic (default)
  │         └─ OpenAI-compatible (optional, bounded, schema validated)
  ├─ Governance policy and simulated transitions
  ├─ SQLite session state + append-only audit
  └─ In-memory PDF/JSON reports
```

## Core flow

1. A Pydantic `Scenario` supplies synthetic change, KPI, telemetry, alarm, log,
   topology, service, customer, incident, problem, configuration, patch, SLA/WLA,
   security, and automation evidence.
2. Data quality quantifies evidence trustworthiness.
3. rolling median, Median Absolute Deviation (MAD), deviation, and guardrails
   quantify pre/post change behavior.
4. Correlation combines timing (35%), scope/topology (30%), and relevant KPI
   deviation (35%).
5. Rules classify service impact and select the controlled recommendation.
6. Confidence is calculated from nine exposed components. Contradictions reduce
   the total.
7. The provider explains—but cannot change—the assessment.
8. Governance validates role, rationale, mandatory evidence, rollback plan,
   security, configuration, and segregation of duties.
9. Approved transitions change only session-local simulated state. Approved and
   blocked attempts are appended to audit.
10. Reports serialize contemporaneous assessment and audit evidence.

## Runtime and concurrency

Each browser receives a random session identifier. The state repository uses that
identifier as its partition key. SQLite is sufficient for a low-volume
demonstration. Audit rows have database `BEFORE UPDATE` and `BEFORE DELETE`
triggers that abort mutation. A session reset deletes only the session's
mutable state and appends a reset event.

## Deployment

`app.py` adds the repository-local `src/` directory to Python's module search path
so Streamlit Community Cloud needs only `requirements.txt`. All application paths
derive from `__file__`; the Python runtime contains no Windows-only assumptions.
PowerShell exists only for local lifecycle convenience.

## Future adapter seam

`adapters.py` defines read-adapter behavior and eight synthetic implementations:
Network Management, Ticketing, CMDB, Metrics, Alarm, Log, Vendor Case, and
Identity/Approval. A production design would implement these behind a secured
integration tier; this prototype never reports a successful external connection.
