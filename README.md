# NOC Assurance Copilot

**AI-Assisted Operations Assurance — Synthetic Prototype**

> Synthetic Demo Data · No Live Network Connection · No Autonomous Network Actions

NOC Assurance Copilot is a synthetic telecom operations prototype that
demonstrates explainable change assurance, incident correlation, problem
detection, SLA/WLA monitoring, configuration compliance, vendor escalation, and
governed AI-assisted operational recommendations.

## Main capabilities

- Five connected operational pages: Command Overview, Change Assurance,
  Incident/Problem/Vendor Control, Governance/Readiness, and Transformation Value.
- Reproducible change, KPI, alarm, log, telemetry, topology, service, incident,
  problem, configuration, patch, security, and SLA/WLA data.
- Calculated data quality, robust pre/post statistics, change correlation,
  deterministic operational rules, and component-based confidence.
- Evidence-linked offline explanations with optional structured external
  explanation and safe fallback.
- Human role, rationale, rollback, evidence, security, configuration, and
  segregation controls.
- Session-isolated state and append-only SQLite audit.
- Change, incident, problem, vendor, patch, configuration, value, and audit
  evidence exports in PDF and structured formats.
- Centralized contextual help, Operational Guidance, calculation details, and
  evidence-rich Plotly hover.

## Architecture

```text
Fixed-seed synthetic scenarios
  → Data quality and robust statistics
  → Temporal/topology/KPI correlation
  → Deterministic rules and calculated confidence
  → Offline explanation or optional validated external explanation
  → Human policy checks and simulated state transition
  → Append-only audit and portable evidence exports
  → Five-page Streamlit interface
```

The deterministic engine owns classification and recommended control. The
optional language model only explains an existing assessment; it cannot alter
rules, confidence, Evidence IDs, safety blockers, simulated state, or historical
audit.

## Synthetic scenarios

1. **Missing statistics without service impact** — monitoring intervals disappear
   briefly while authentication, protocol success, synthetic tests, alarms, and
   customer indicators remain healthy. The control is continued observation, not
   rollback.
2. **Expected new normal after node isolation** — an approved topology change
   redistributes traffic while service success remains stable and capacity
   headroom stays above 30%. The control is a validated baseline update and
   continued busy-hour observation.
3. **Confirmed service degradation** — registration success falls, timeout rate
   rises, synthetic tests fail, customer signals increase, and resource
   reachability remains healthy. The recommendation is controlled rollback
   authorization, incident coordination, unrelated-change freeze, and
   multi-domain/vendor escalation.

All scenarios use seed `20260730`.

## Local setup

Prerequisite: Python 3.12 available as `python`.

```powershell
.\scripts\setup.ps1
```

Setup creates `.venv`, installs exact dependencies, creates an ignored local
environment file from the example, generates datasets, initializes runtime
state, and runs an application smoke test.

## Run Streamlit

```powershell
.\scripts\run.ps1
```

Open `http://localhost:8501`.

## Testing

```powershell
.\scripts\test.ps1
.\scripts\deploy_check.ps1
```

The test command begins with the permanent repository privacy gate, then runs
pytest, coverage, Ruff lint/format, and strict mypy. Deployment checks validate
privacy, secret exclusions, Safe Demo Mode, Linux-compatible Python, report
generation, and Streamlit startup.

## Operating modes

| Mode | Decision | Explanation | External calls |
|---|---|---|---|
| `safe_demo` | Deterministic | Local structured renderer | Never |
| `offline` | Deterministic | Local structured renderer | Never |
| `online` | Deterministic | Optional validated external JSON | Explicit opt-in |

Safe Demo Mode is the public default and needs no API key. Online mode requires
`APP_MODE=online`, `LLM_PROVIDER=openai_compatible`,
`ENABLE_EXTERNAL_LLM=true`, and server-side endpoint, key, and model settings.
Timeout, retry, structured-output, and per-session call limits apply. Failure
returns the same deterministic decision with a local explanation.

## Security design

- Synthetic and read-only by design.
- No live adapters, network command path, SSH, shell, arbitrary code, or
  autonomous remediation.
- No secrets in Git or browser output.
- External processing is visible, opt-in, synthetic-only, and bounded.
- Human rationale and authority are required for controlled state transitions.
- Approved and blocked actions preserve evidence, rules, prior/new state, and
  policy results in append-only audit.
- Portable filenames and structured model output are validated.
- A prohibited-content policy blocks test and deployment when privacy terms are
  found anywhere in public repository content.

## Deployment

Use Streamlit Community Cloud with:

- Repository: `Sultan2800/NOC-Assurance-Copilot`
- Branch: `main`
- Entry point: `app.py`
- Python: `3.12`
- Default mode: `safe_demo`

No secrets are required for Safe Demo Mode. Complete setup, verification,
emergency external-call disablement, and credential-rotation steps are in
[`docs/STREAMLIT_DEPLOYMENT.md`](docs/STREAMLIT_DEPLOYMENT.md).

## Repository structure

```text
app.py                     Streamlit entry point and five-page navigation
config/                    Rules, thresholds, timers, and privacy policy
src/noc_assurance/         Models, engines, governance, reports, data, and UI
data/synthetic/            Generated reproducible datasets
data/runtime/              Ignored disposable local state
tests/                     Unit, integration, UI, and privacy validation
scripts/                   Windows lifecycle, reports, privacy, and deployment checks
docs/                      Architecture, controls, traceability, and operations
sample_outputs/            Ready-made synthetic evidence exports
```

## Screenshots

The command overview screenshot is stored at
[`docs/assets/noc-command-overview.png`](docs/assets/noc-command-overview.png).

## Limitations

This reference implementation has no live integrations or execution. Its
statistics, thresholds, and data are illustrative. Production adoption requires
formal security architecture, identity and access control, integration
certification, data and model governance, resilience, observability, operational
calibration, release controls, and customer approval. See
[`docs/LIMITATIONS.md`](docs/LIMITATIONS.md).

## License

Released under the MIT License. See [`LICENSE`](LICENSE).
