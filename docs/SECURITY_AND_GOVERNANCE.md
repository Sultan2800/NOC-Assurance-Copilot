# Security and Governance

## Safety properties

- The product contains no network-command method, shell UI, SSH client, vendor
  CLI, `kubectl`, arbitrary code, or autonomous remediation path.
- All operational data is synthetic and suitable for public demonstration.
- Safe Demo and Offline modes instantiate no external provider.
- Online explanation is opt-in, server-side, synthetic-only, bounded by timeout,
  retry, and session-call limit, and validated as strict Pydantic output.
- A model response cannot modify rules, confidence, state, or historical audit.
- API keys are read from environment or Streamlit secrets and never rendered.
- Report filenames discard paths and unsafe characters.

## Human control

The simulated roles are L1 Operator, L2 Engineer, Incident Commander, Operations
Domain Manager, Change Approver, and Vendor Manager. Each action has an
allowlist. Meaningful rationale is mandatory. High-risk rollback requires a
validated plan and an authorized independent role. The change requester cannot
approve their own high-risk action.

Every attempt—approved or blocked—records timestamp, session, role, action,
rationale, Evidence IDs, previous/new state, required approval, status, rules,
policy blockers, and the contemporaneous recommendation.

## Critical blockers

- Critical security policy violation.
- Failed segregation of duties.
- Missing human rationale or unauthorized role.
- Unvalidated rollback plan.
- Missing mandatory evidence for closure.
- Unresolved observed-state or CMDB mismatch for closure.

## Production gap

A production implementation would require formal data classification, privacy
impact analysis, customer security approval, SSO and least privilege, secrets
vault, encryption controls, integration allowlisting, security testing,
high-availability audit storage, retention policy, change/release controls,
incident response, model governance, vendor assurance, and operational acceptance.
