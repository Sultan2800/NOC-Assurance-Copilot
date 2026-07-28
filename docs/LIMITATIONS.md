# Limitations

- Synthetic demonstration data only.
- No live network, customer, OSS/BSS, Network Management, ticketing, CMDB,
  monitoring, vendor, or identity integration.
- No supplier-proprietary interfaces, commands, logos, data, or endorsement.
- No autonomous execution, remediation, approval, incident closure, or change
  closure.
- Statistical baselines, thresholds, and scenarios are illustrative; they are
  not calibrated to a production network.
- The optional external LLM explains a prior deterministic decision and can fail
  safely; it is not needed for the public app.
- Public deployment uses Safe Demo Mode by default.
- SQLite and simulated role selection are appropriate only for a technical
  prototype, not enterprise identity, concurrency, retention, or legal audit.
- The prototype does not establish definitive root cause.

Production use would require security architecture and testing, resilient
integration design, identity and authorization, customer and regulatory
approval, data governance, model governance, threshold calibration, operational
validation, high availability, observability, support processes, release/change
governance, and formal acceptance by all accountable parties.
