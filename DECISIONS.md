# Technical Decision Log

## D-001 — Rules own decisions; language models only explain

The deterministic rule engine produces classification, recommendation, safety
blockers, and Evidence IDs. The optional model receives only synthetic,
redacted, structured context and must return a validated explanation. This
preserves repeatability, safety, and auditability during endpoint failure.

## D-002 — Interpretability before predictive complexity

Rolling medians, Median Absolute Deviation, percentage deviation, temporal
proximity, and topology matching are used instead of an opaque model. The three
demonstration cases do not justify an Isolation Forest dependency.

## D-003 — One Streamlit process with callable pages

`st.navigation` and five callable pages keep common sidebar state and mode
indicators consistent. This follows the current Streamlit navigation API and
avoids a backend or frontend service that would add unnecessary runtime risk.

## D-004 — Session-isolated state with append-only SQLite audit

Mutable demo state is namespaced by a generated session identifier. Audit rows
can only be inserted and read through normal repository APIs. Reset replaces
session state but preserves history and appends a reset event.

## D-005 — Public deployment makes zero external calls by default

`safe_demo` and `offline` never instantiate or call an HTTP provider. Online use
requires all opt-in settings, a configured key/model/base URL, bounded timeout,
bounded retry count, and a per-session call budget. Any failure returns the
offline explanation.

## D-006 — Synthetic adapters are contracts, not fake integrations

Network, ticketing, CMDB, metrics, alarm, log, vendor-case, and identity/approval
adapters expose read-only scenario-backed records and label their data as
synthetic. Every snapshot reports `Not connected`, while contract readiness,
simulated freshness, and data state remain independently visible. No
integration-success claim is shown.

## D-007 — Evidence packs are generated in memory

PDF, JSON, CSV, and Markdown content is returned as bytes for Streamlit downloads.
This reduces shared-host filesystem risk. Only deterministic, non-sensitive
ready-made examples are written under `sample_outputs/`.

## D-008 — Package pins favor reproducible current releases

Dependencies are exact-pinned after checking current package indexes. The app
targets Python 3.12, the current Streamlit navigation/help APIs, Pydantic v2
validation, HTTPX bounded timeouts, and pure-Python ReportLab PDFs.

## D-009 — Privacy is a release-blocking quality gate

A YAML policy defines terms that cannot appear in repository paths, text,
generated JSON, PDF text/metadata, databases, or image metadata. The recursive
audit runs before tests and deployment checks. Only the policy file and
development-tool internals/caches are excluded.

## D-010 — Live AI uses the lowest-cost compatible model

The optional OpenAI path uses `gpt-5-nano` with minimal reasoning, a 400-token
completion ceiling, manual invocation, and session/process call budgets. The
model generates narrative fields only; locally calculated decisions, evidence,
and next steps are copied into the final response after schema validation.

## D-011 — RAG is simulated through a replaceable governed contract

A deterministic lexical and metadata retriever selects three bounded passages
from versioned, approved synthetic operational documents. It returns document
IDs, versions, excerpts, relevance, and matched terms through the same read-only
contract expected from a future enterprise retriever. Retrieved knowledge guides
the explanation but cannot become measured evidence or decision authority.
