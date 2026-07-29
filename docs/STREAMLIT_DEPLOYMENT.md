# Streamlit Community Cloud Deployment

The deployment target is:

- Repository: `Sultan2800/NOC-Assurance-Copilot`
- Branch: `main`
- Entry point: `app.py`
- Python: `3.12`
- Public default: Safe Demo Mode

The steps follow the current Streamlit Community Cloud flow.

## 1. Prepare GitHub

1. Run `.\scripts\test.ps1`.
2. Run `.\scripts\deploy_check.ps1`.
3. Confirm `git status` contains no `.env`, `.streamlit/secrets.toml`, database,
   virtual environment, API key, or token.
4. Push the verified commit to `main`.
5. Open the GitHub repository and confirm `app.py`, `requirements.txt`, and
   `.streamlit/config.toml` are visible.

## 2. Create the Community Cloud app

1. Open `https://share.streamlit.io` and sign in with the GitHub account that can
   read the repository.
2. In the workspace, click **Create app**.
3. If asked whether an app already exists, select **Yup, I have an app**.
4. Enter repository `Sultan2800/NOC-Assurance-Copilot`.
5. Select branch `main`.
6. Enter file path `app.py`.
7. Optionally choose an available memorable subdomain such as
   `noc-assurance-copilot`.
8. Open **Advanced settings** and select Python `3.12`.

## 3. Safe Demo secrets

Safe Demo requires no secrets. If explicit settings are desired, paste only:

```toml
APP_MODE = "safe_demo"
LLM_PROVIDER = "offline"
ENABLE_EXTERNAL_LLM = false
```

Never paste an API key into a public deployment unless Online Mode is deliberately
required.

## 4. Launch and inspect

1. Click **Deploy**.
2. Watch build and startup logs.
3. Confirm dependencies install from `requirements.txt`.
4. Confirm the app shows five navigation items and no traceback.
5. Open **Manage app → Logs** when diagnosing startup or runtime errors.
6. After settings change, choose **Reboot app** from app management.

## 5. Verify Safe Demo Mode

1. Confirm the persistent labels: Synthetic Demo Data, No Live Network
   Connection, No Autonomous Network Actions.
2. Confirm the sidebar says `Safe Demo` and External LLM `Disabled`.
3. Run Scenario 1 and confirm missing statistics recommend observation, not
   rollback.
4. Run Scenario 2 and confirm expected redistribution recommends a validated new
   baseline.
5. Run Scenario 3, record the simulated rollback, declare the simulated Major
   Incident, generate both PDFs, and inspect the audit.
6. Click Reset Demo and confirm initial state returns while the reset audit event
   remains.

## 6. Optional Online LLM Mode

In **Manage app → Settings → Secrets**, add:

```toml
APP_MODE = "online"
LLM_PROVIDER = "openai_compatible"
ENABLE_EXTERNAL_LLM = true
LLM_BASE_URL = "https://api.openai.com/v1"
LLM_API_KEY = "your-server-side-secret"
LLM_MODEL = "gpt-5-nano"
LLM_TIMEOUT_SECONDS = 20
LLM_MAX_RETRIES = 1
MAX_LLM_CALLS_PER_SESSION = 2
MAX_LLM_CALLS_PER_SERVER = 25
LLM_MAX_COMPLETION_TOKENS = 400
```

Save and reboot. Confirm the UI shows `gpt-5-nano` as ready. No request is sent
until the operator clicks **Generate Live AI Explanation**. Only synthetic
structured context is sent, including bounded excerpts from approved synthetic
runbooks. The model can generate only summary, rationale, and uncertainty.
Classification, recommendation, Evidence IDs, Knowledge Document IDs, and next
steps remain deterministic. If schema or endpoint behavior is incompatible, the
page shows the offline fallback without changing the decision.

## 7. Disable external calls immediately

Set either:

```toml
APP_MODE = "safe_demo"
ENABLE_EXTERNAL_LLM = false
```

Save and reboot the app. Both values are checked; disabling either is sufficient.
Then remove the API key from Streamlit secrets if it is no longer needed.

## 8. Credential exposure response

If a credential was committed, logged, pasted into UI, or otherwise exposed:

1. Disable/revoke it at the provider immediately.
2. Set Safe Demo Mode and `ENABLE_EXTERNAL_LLM=false`; reboot.
3. Create a new credential with the minimum allowed scope and a unique value.
4. Remove the exposed value from current files and Git history using an
   organization-approved secret-removal procedure.
5. Review GitHub access/audit logs and provider usage.
6. Add the replacement only to Streamlit secret management—not Git.
7. Test with a low call limit, then rotate again if policy requires.

## Common failures

| Symptom | Likely cause | Correction |
|---|---|---|
| Module import error | Wrong entry point or missing `src` bootstrap | Select root `app.py`; confirm repository files |
| Dependency resolution fails | Stale/incompatible pin | Re-run setup/deployment check with Python 3.12 and commit a verified pin |
| App starts but has no pages | Wrong file selected | Use `app.py`, not a module under `src/` |
| Secrets error | Malformed TOML | Use `KEY = "value"` syntax; remove duplicate keys |
| Online explanation falls back | Endpoint timeout, auth, unsupported JSON schema, or malformed output | Inspect logs; verify base URL/model; Safe Demo remains functional |
| Report download fails | ReportLab install/runtime failure | Confirm pinned `reportlab` and run deployment check |
| SQLite write error | Shared host restart or filesystem issue | Reboot; runtime state is disposable synthetic data |
| Theme/layout differs | Cached deployment | Reboot and hard-refresh |

Community Cloud deployment is intentionally not automated from application code;
it requires the repository owner's authenticated browser session.
