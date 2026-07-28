# Decision Logic

## Data-quality score

The score is not random:

| Component | Weight | Example deductions |
|---|---:|---|
| Completeness | 40 | Proportional to missing observations |
| Freshness | 20 | Four points per stale interval |
| Validity | 15 | 7.5 points per impossible rate |
| Uniqueness | 10 | Three points per duplicate |
| Ordering | 5 | 2.5 points per out-of-order timestamp |
| Change-window coverage | 10 | 2.5 points per gap in the window |

`≥95` is healthy, `60–94.99` degraded, and `<60` failed.

## Statistical layer

For each KPI:

- Baseline = median of pre-change observations.
- Current = median of post-change observations.
- MAD = median of absolute differences from the pre-change median.
- Deviation % = `(current − baseline) / baseline × 100`.
- Guardrail direction is explicit: low success/reachability/headroom is risky;
  high timeout/failure/utilization is risky.

## Change correlation

`0.35 × temporal proximity + 0.30 × topology/scope match + 0.35 × relevant KPI
deviation`. A score of `0.75` or above is High.

Correlation supports the controlled action; it is not presented as definitive
root cause.

## Rules

- Missing performance statistics alone do not recommend rollback.
- Healthy reachability cannot override degraded service/customer KPIs.
- Confirmed impact requires multiple independent service signals or a critical
  signal.
- Rollback requires confirmed impact, high change correlation, and guardrail
  breach.
- A new normal requires an approved topology change, stable service success,
  capacity headroom above 30%, and no confirmed customer impact.
- Missing mandatory evidence, unresolved configuration/CMDB drift, an unvalidated
  rollback plan, critical security violation, or segregation failure blocks the
  applicable decision.
- Insufficient evidence is `Uncertain`, never a confident RCA.
- Every recommendation includes named Evidence IDs.

## Confidence

`20% evidence completeness + 15% independent signals + 15% analytics/rule
agreement + 10% resource match + 10% temporal proximity + 15% data quality + 10%
customer signal + 5% topology consistency − 8% per contradiction`.

The result is bounded to `[0,1]`. An uncertain assessment is capped below 70%.
The LLM cannot supply or overwrite confidence.

## Expected outcomes

| Scenario | Classification | Recommendation |
|---|---|---|
| 1 | Observability Degradation; No Confirmed Service Impact | Continue Observation; Do Not Roll Back |
| 2 | Expected Topology-Driven Traffic Redistribution | Accept New Operational Baseline |
| 3 | Confirmed Customer-Impacting Service Degradation | Initiate Approved Rollback; declare Major Incident; freeze unrelated changes; escalate |
