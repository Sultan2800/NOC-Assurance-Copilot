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
  ├─ Eight synthetic operational sources
  │    └─ Production-shaped read-only adapter contracts
  ├─ Data Quality Engine
  ├─ Statistical Analytics Engine
  ├─ Change Correlation Engine
  ├─ Deterministic Rule Engine
  ├─ Calculated Confidence Engine
  ├─ Evidence Package
  ├─ Knowledge Retriever
  │    └─ Approved synthetic runbooks and standards
  ├─ Explanation Provider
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
7. Deterministic lexical and metadata retrieval selects three versioned passages
   from the approved synthetic knowledge corpus. The resulting Knowledge
   Document IDs and excerpts form a bounded RAG context.
8. The provider is manually invoked and generates only a validated summary,
   rationale, and uncertainty. Governed assessment and retrieval fields are
   reattached locally, so the provider cannot change the decision or references.
9. Governance validates role, rationale, mandatory evidence, rollback plan,
   security, configuration, and segregation of duties.
10. Approved transitions change only session-local simulated state. Approved and
   blocked attempts are appended to audit.
11. Reports serialize contemporaneous assessment and audit evidence.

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
Network Management, Performance Management, Alarm Management, Log Management,
Ticketing, CMDB, Vendor Cases, and Identity/Approval. Each implementation returns
a production-shaped source snapshot with scenario-backed records, simulated
freshness, data state, and an explicit `Not connected` status. A production
design would implement these contracts behind a secured integration tier; this
prototype never reports a successful external connection.

## Future knowledge-retrieval seam

`retrieval.py` defines a read-only `KnowledgeRetriever` contract and a local
synthetic implementation. The current corpus contains approved fictional
runbooks, procedures, engineering standards, and control guides. A production
implementation can replace this backend with enterprise search or a vector
store while preserving the bounded `RagContext` contract, document IDs,
versions, excerpts, and data-boundary controls.
