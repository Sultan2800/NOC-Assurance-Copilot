# NOC Assurance Copilot

**AI-Assisted Operations Assurance — Synthetic Prototype**

> Synthetic Demo Data · No Live Network Connection · No Autonomous Network Actions

NOC Assurance Copilot is a governed telecom operations prototype built with
Python and Streamlit. It demonstrates how synthetic operational evidence can be
correlated into explainable, deterministic recommendations while keeping human
authority, policy checks, uncertainty, and audit evidence visible.

This file is both the project guide and the current engineering handoff. A new
agent should read it before changing code, deployment, repository visibility, or
external-provider settings.

## Current status

Snapshot date: **2026-07-28** (Asia/Riyadh).

| Area | Current state |
|---|---|
| Workspace | `V:\NOC-Assurance-Copilot` |
| GitHub | `Sultan2800/NOC-Assurance-Copilot` |
| Repository visibility | **Public** (changed by the owner on 2026-07-29) |
| Default branch | `main` |
| Deployed source commit | `7465f95163bf61db79a1c1f081326add9bdf3e0b` |
| Streamlit app | `https://noc-assurance-copilot.streamlit.app` |
| App visibility | **Still private.** Streamlit app viewer access is a separate setting from repository visibility and must be changed in Manage app → Settings → Sharing |
| Streamlit source | `main` → `app.py` |
| Cloud runtime | Python `3.12.13` |
| Streamlit version | `1.60.0` |
| Application mode | `safe_demo` |
| External LLM | Disabled / offline |
| Cloud secrets | None required or configured for Safe Demo |
| Deployment state | Live and rendering successfully |
| Required engineering work | None; the requested implementation and deployment are complete |

The local and remote `main` references matched at the deployed commit. Always run
`git status` and compare local/remote hashes again before assuming this remains
true.

## Live deployment

- App: [noc-assurance-copilot.streamlit.app](https://noc-assurance-copilot.streamlit.app)
- Repository: [Sultan2800/NOC-Assurance-Copilot](https://github.com/Sultan2800/NOC-Assurance-Copilot)
- Branch: `main`
- Entrypoint: `app.py`
- Custom subdomain: `noc-assurance-copilot`
- Python selected in Streamlit Advanced settings: `3.12`
- Build log confirmation: Python `3.12.13`, Streamlit `1.60.0`

Streamlit has GitHub authorization to read private repositories for this account.
That OAuth authorization is account-level and broader than this single
repository. Review or revoke it from GitHub Authorized OAuth Apps if the access
is no longer required.

The repository is public, but the deployed app is not. Making a GitHub
repository public does not publish the Streamlit app: viewer access is an
app-level setting. Until it is changed under **Manage app → Settings →
Sharing**, `noc-assurance-copilot.streamlit.app` answers `303` to
`share.streamlit.io/-/auth/app` and anyone opening the link sees a sign-in
screen. Do not change repository or app visibility without explicit owner
approval.

## Delivery history: A to Z

1. Inspected the workspace, Git state, remote, branch, and repository boundary.
2. Defined the product as a synthetic, read-only telecom assurance prototype.
3. Created typed Pydantic domain models and external YAML configuration.
4. Built fixed-seed synthetic scenarios and reproducible supporting datasets.
5. Implemented data quality, robust statistics, temporal/topology/KPI
   correlation, deterministic decision rules, and calculated confidence.
6. Implemented SLA/WLA, recurring-problem, configuration, patch-readiness, and
   non-financial automation-value engines.
7. Added human authority checks, rationale requirements, rollback validation,
   mandatory evidence, segregation of duties, simulated transitions, and an
   append-only SQLite audit.
8. Added an offline explanation renderer plus an optional bounded
   OpenAI-compatible provider. The provider can explain but cannot change the
   deterministic result.
9. Built eight evidence exports in PDF and structured formats.
10. Built five connected Streamlit pages, shared sidebar state, contextual help,
    Operational Guidance, calculation details, and evidence-rich Plotly hover.
11. Added Windows lifecycle scripts, exact dependency pins, deployment
    configuration, sample outputs, and technical documentation.
12. Added a permanent recursive privacy gate covering paths, source text,
    generated files, PDF text and metadata, databases, and image metadata.
13. Removed all out-of-scope contextual material before the first Git push. It
    was never committed or pushed.
14. Recreated the repository as a single clean root commit on `main`, with no
    extra branches, tags, releases, workflow artifacts, or alternate Git refs.
15. Completed unit, integration, UI, coverage, lint, formatting, typing,
    deployment, startup, report, reproducibility, reset, and privacy checks.
16. Authenticated GitHub CLI as `Sultan2800` and pushed the clean commit to the
    private repository.
17. Connected Streamlit Community Cloud to GitHub private-source access.
18. Configured repository, branch, entrypoint, subdomain, and Python runtime in
    Streamlit.
19. Deployed the app and confirmed it rendered in Safe Demo Mode with synthetic
    data and the external LLM disabled.
20. Inspected Streamlit build logs, confirmed the selected Python environment and
    dependency installation, removed the temporary local browser cache, and
    reran the privacy audit successfully.

`TASKS.md` records the implementation sequence but predates the final push and
cloud launch. Its final two unchecked lines are complete. This README is the
newer source for delivery status.

## Product capabilities

- NOC priority and service-health overview.
- Eight production-shaped synthetic source contracts with scenario-backed record previews.
- Change-window KPI comparison with robust baselines and safety guardrails.
- Telemetry-quality scoring and observability-degradation detection.
- Evidence-linked service-impact and change-correlation assessment.
- Controlled Incident, Problem, Change, and supplier-escalation workflows.
- SLA/WLA timer exposure and escalation recommendations.
- Configuration drift and record reconciliation.
- Patch and upgrade readiness with hard blockers.
- Operational automation value in non-financial units.
- Centralized contextual help, Operational Guidance, calculation details, and
  evidence-rich chart hover.
- PDF and structured exports with visible synthetic-data boundaries.

## Five application pages

1. **NOC Command Overview** — operational queue, service risk, data quality,
   telemetry freshness, timers, and management indicators.
2. **AI-Assisted Change Assurance** — baseline comparison, correlation,
   deterministic assessment, calculated confidence, evidence package, synthetic
   RAG retrieval, human decision, and evidence export.
3. **Incident, Problem & Vendor** — incident controls, repeated-pattern
   detection, escalation completeness, and supplier evidence.
4. **Governance & Readiness** — configuration, patch, security, policy,
   segregation, readiness, and audit controls.
5. **Transformation Value** — transparent non-financial automation and assurance
   measures.

## Synthetic scenarios

All scenarios use seed `20260730`.

1. **Missing statistics without service impact** — monitoring intervals
   disappear briefly while service and customer indicators remain healthy. The
   controlled response is continued observation.
2. **Expected new normal after node isolation** — an approved topology change
   redistributes traffic while service success and capacity headroom remain
   healthy. The controlled response is a validated baseline update and continued
   observation.
3. **Confirmed service degradation** — registration success falls, timeout rate
   rises, synthetic tests fail, and customer signals increase. The controlled
   response includes rollback authorization, incident coordination, unrelated
   change freeze, and multi-domain escalation.

No resource, service, identifier, metric, alarm, log, change, incident, outcome,
or operational record represents a live environment.

## Architecture

```text
Eight synthetic operational sources
  → Production-shaped read-only adapter contracts
  → Typed domain validation
  → Data quality and robust statistics
  → Temporal, topology, and KPI correlation
  → Deterministic rules and calculated confidence
  → Evidence package + approved synthetic RAG context
  → Offline explanation or optional validated external explanation
  → Human policy checks and simulated state transition
  → Append-only audit and portable evidence exports
  → Five-page Streamlit interface
```

The deterministic engine owns classification, recommendation, safety blockers,
confidence inputs, and Evidence IDs. A replaceable read-only retrieval contract
selects versioned synthetic runbook passages and exposes Knowledge Document IDs.
The optional language model receives only this bounded synthetic package and
cannot alter decisions, evidence, retrieved references, policy, simulated state,
or historical audit.

### Important implementation boundaries

- `app.py` is the only cloud entrypoint.
- Application packages live under `src/noc_assurance/`.
- `app.py` adds the local `src/` directory to Python's module path for Streamlit
  Community Cloud.
- All deployed Python paths are platform-neutral.
- PowerShell is only a local lifecycle convenience.
- Browser sessions receive isolated simulated state.
- SQLite runtime state is disposable; audit history is append-only through
  normal repository APIs.
- Reports are generated in memory. Only deterministic examples are stored in
  `sample_outputs/`.

## Operating modes

| Mode | Decision source | Explanation source | External calls |
|---|---|---|---|
| `safe_demo` | Deterministic | Local structured renderer | Never |
| `offline` | Deterministic | Local structured renderer | Never |
| `online` | Deterministic | Optional validated external JSON | Explicit opt-in |

Safe Demo is the default and requires no secret. Online explanation requires all
of the following:

```text
APP_MODE=online
LLM_PROVIDER=openai_compatible
ENABLE_EXTERNAL_LLM=true
LLM_BASE_URL=<approved endpoint>
LLM_API_KEY=<server-side secret>
LLM_MODEL=gpt-5-nano
MAX_LLM_CALLS_PER_SESSION=2
MAX_LLM_CALLS_PER_SERVER=25
LLM_MAX_COMPLETION_TOKENS=400
```

The external call is made only when the operator clicks **Generate Live AI
Explanation**. Timeouts, retries, strict schema validation, short output limits,
and both session and process call budgets are enforced. The model generates only
the narrative fields; classification, recommendation, Evidence IDs, Knowledge
Document IDs, and next steps remain local and deterministic. Any provider failure
falls back to the same deterministic result with a local explanation.

Do not enable Online Mode, add a provider secret, or send data externally
without explicit owner approval.

## Security and privacy invariants

- Synthetic and read-only by design.
- No live network adapter, network command path, SSH, arbitrary code, or
  autonomous remediation.
- No autonomous approval or record closure.
- No secrets in Git, browser output, reports, or sample files.
- Safe Demo and Offline modes make no external calls.
- High-risk simulated actions require human authority, rationale, evidence,
  rollback validation, and segregation of duties.
- Approved and blocked attempts preserve rules, evidence, prior/new state, and
  policy results in append-only audit.
- The privacy audit is a release-blocking gate.

The authoritative prohibited-content policy is:
[`config/prohibited_public_terms.yaml`](config/prohibited_public_terms.yaml).

Before saving any repository file, especially generated text, PDF, image,
database, or documentation, run:

```powershell
.\.venv\Scripts\python.exe .\scripts\privacy_audit.py
```

The audit scans untracked files as well as tracked content. Keep browser
profiles, downloaded pages, temporary screenshots, caches, and unrelated
material outside the repository. If a temporary artifact is created under the
workspace, remove it before the final audit.

## Local setup

Prerequisite: Python 3.12 available as `python`.

```powershell
.\scripts\setup.ps1
```

Setup performs the following:

1. Creates `.venv` if needed.
2. Installs exact dependencies from `requirements.txt`.
3. Creates ignored `.env` from `.env.example`.
4. Generates the fixed-seed datasets.
5. Initializes disposable runtime state.
6. Runs the application integration smoke test.

## Run locally

```powershell
.\scripts\run.ps1
```

Open `http://localhost:8501`.

Reset disposable local demo state with:

```powershell
.\scripts\reset_demo.ps1
```

## Quality gates

Run the complete verification suite:

```powershell
.\scripts\test.ps1
.\scripts\deploy_check.ps1
```

The test script runs:

1. Recursive privacy audit.
2. Unit, integration, and UI tests.
3. Coverage with an enforced 85% minimum.
4. Ruff lint.
5. Ruff format check.
6. Strict mypy.

The deployment check validates:

- Privacy policy.
- Required deployment files.
- Secret exclusions.
- Platform-neutral deployed Python.
- Safe Demo external-call disablement.
- PDF generation.
- Streamlit startup.

### Last validated quality baseline

| Check | Result |
|---|---|
| Tests | `43 passed` |
| Coverage | `92.28%` |
| Coverage gate | Passed (`>=85%`) |
| Ruff lint | Passed |
| Ruff format | Passed |
| Strict mypy | Passed |
| Deployment check | Passed |
| Privacy audit after deployment cleanup | Passed |
| Live Streamlit render | Passed |

Documentation-only changes must still pass the privacy audit because prohibited
content can be introduced outside Python source.

## Streamlit deployment and recovery

Current deployment configuration:

```text
Repository: Sultan2800/NOC-Assurance-Copilot
Branch: main
Entrypoint: app.py
Subdomain: noc-assurance-copilot
Python: 3.12
Secrets: none
```

GitHub pushes to `main` are the deployment source. Before any future push:

```powershell
git status --short
.\scripts\test.ps1
.\scripts\deploy_check.ps1
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

After a verified push, monitor **Manage app → Logs**. Reboot only if Streamlit
does not automatically reload the new source or a settings change requires it.

If external calls must be disabled immediately, set either:

```toml
APP_MODE = "safe_demo"
ENABLE_EXTERNAL_LLM = false
```

Then remove any unused provider secret and reboot the app.

See [docs/STREAMLIT_DEPLOYMENT.md](docs/STREAMLIT_DEPLOYMENT.md) for detailed
deployment, recovery, and credential-response procedures.

## Repository structure

```text
app.py                         Streamlit entrypoint and navigation
config/                        Rules, thresholds, timers, privacy policy
src/noc_assurance/models/      Typed domain models
src/noc_assurance/adapters.py  Synthetic source contracts and record snapshots
src/noc_assurance/engines/     Analytics and deterministic control engines
src/noc_assurance/llm/         Offline and optional external explanations
src/noc_assurance/reports/     PDF and structured evidence generation
src/noc_assurance/ui/          Five pages, sidebar, charts, hints, theme
src/noc_assurance/privacy.py   Recursive privacy gate
data/synthetic/                Fixed-seed datasets
data/runtime/                  Ignored disposable local state
tests/                         Unit, integration, UI, and privacy checks
scripts/                       Setup, run, reset, test, privacy, deployment
docs/                          Architecture, logic, controls, operations
sample_outputs/                Deterministic evidence examples
PROJECT_CONTEXT.md             Product and boundary summary
DECISIONS.md                   Technical decision record
TASKS.md                       Historical implementation checklist
```

## Documentation map

- [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) — purpose, boundary, capabilities, and
  deployment requirements.
- [DECISIONS.md](DECISIONS.md) — major engineering decisions and rationale.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — process boundary, core flow,
  runtime, and adapter seam.
- [docs/DECISION_LOGIC.md](docs/DECISION_LOGIC.md) — calculations,
  classification, correlation, and confidence.
- [docs/SECURITY_AND_GOVERNANCE.md](docs/SECURITY_AND_GOVERNANCE.md) — authority,
  policy, audit, and external-processing controls.
- [docs/CAPABILITY_TRACEABILITY.md](docs/CAPABILITY_TRACEABILITY.md) — capability
  to implementation and verification mapping.
- [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — synthetic data entities
  and fields.
- [docs/STREAMLIT_DEPLOYMENT.md](docs/STREAMLIT_DEPLOYMENT.md) — deployment and
  recovery runbook.
- [docs/LIMITATIONS.md](docs/LIMITATIONS.md) — prototype limits and production
  adoption gaps.
- [docs/TOOLTIP_AND_HINT_GUIDE.md](docs/TOOLTIP_AND_HINT_GUIDE.md) — UI help and
  calculation-hint conventions.

## Agent handoff protocol

Any agent continuing this project should:

1. Check for repository and user-level `AGENTS.md` instructions before acting.
2. Read this README, `PROJECT_CONTEXT.md`, `DECISIONS.md`, and the relevant file
   under `docs/`.
3. Run `git status --short` and preserve any owner changes.
4. Confirm GitHub identity before remote work:

   ```powershell
   gh auth status
   gh repo view Sultan2800/NOC-Assurance-Copilot --json visibility,defaultBranchRef,url
   ```

5. Treat the repository and deployed app as private unless the owner explicitly
   changes that decision.
6. Keep Safe Demo Mode and the external LLM disabled unless explicitly asked to
   change them.
7. Never add live operational data, personal material, secrets, browser
   profiles, or unrelated artifacts.
8. Make focused changes that preserve deterministic decision ownership, human
   authority, evidence links, and audit immutability.
9. Run the smallest relevant tests during development, then run the privacy gate
   and full relevant quality checks before completion.
10. Do not push, change visibility, modify OAuth access, alter Streamlit
    settings, or redeploy without explicit owner authorization.
11. Report what changed, verification results, current Git state, and any
    remaining uncertainty.

### Safe first commands for a new agent

```powershell
Set-Location V:\NOC-Assurance-Copilot
git status --short
git log -1 --oneline
gh auth status
.\.venv\Scripts\python.exe .\scripts\privacy_audit.py
```

If the virtual environment is missing, use `.\scripts\setup.ps1` instead of
creating an alternate environment or changing dependency versions.

## Known limitations

This is a reference implementation with illustrative synthetic thresholds and
mock adapter contracts. It is not a production Network Management, IT Service
Management, configuration, identity, or supplier platform.

Production adoption would require certified integrations, identity and least
privilege, formal security and data governance, resilience, observability,
operational calibration, model governance, controlled release processes, and
formal validation.

## Screenshot

The approved command overview image is stored at
[docs/assets/noc-command-overview.png](docs/assets/noc-command-overview.png).

## License

Released under the MIT License. See [LICENSE](LICENSE).
