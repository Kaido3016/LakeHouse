# Monitoring contract

The deployment enables Application Insights and input/output data collection. A
production monitor should join four signal groups:

1. **Service:** availability, request rate, latency percentiles, errors, throttling.
2. **Data:** schema validity, missingness, ranges, category/feature distribution.
3. **Model:** prediction distribution, drift, calibration, delayed accuracy/F1.
4. **Business:** the domain outcome the model is intended to influence.

`scripts/check_drift.py` provides an explainable PSI demonstration and exits
non-zero on critical shift. It is useful as a CI or scheduled-job building block;
it is not evidence that a production monitoring service has been configured.

Recommended alert routing:

| Signal | Warning | Critical | Owner |
|---|---:|---:|---|
| Endpoint 5xx rate | >1% / 5 min | >5% / 5 min | ML platform |
| p95 latency | >750 ms | >1500 ms | ML platform |
| PSI per feature | ≥0.10 | ≥0.25 | ML engineering |
| Missing-value increase | >2 pp | >10 pp | Data engineering |
| Quality KPI | team-defined | release SLO breach | Product owner |

Thresholds are starting points; establish client-specific baselines and error
budgets before production.
