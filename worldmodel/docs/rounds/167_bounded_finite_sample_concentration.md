# Round 167: Bounded Finite-Sample Cluster Concentration

Date: 2026-08-10  
Decision: accepted under declared assumptions, 9/9 gates  
Training calls: 0

## Estimand and method

The estimand is equal-weight causal-program object-position RMSE. Each program
contributes one mean squared loss, avoiding row-level pseudoreplication. Every
coordinate error must be at most 0.2 m; exceeding the bound causes mandatory
abstention and creates no evaluation report.

For 18 cluster losses in `[0, 0.04]`, a two-sided Hoeffding interval bounds mean
squared loss at confidence 0.90. Monotonic square-root mapping produces the RMSE
interval. The exact mean-loss radius is `0.0115387892 m²`.

## Known-population audit

| Scenario | Coverage | Mean width |
|---|---:|---:|
| bounded uniform | 0.999 | 0.11947 m |
| bounded skewed | 1.000 | 0.13648 m |
| bounded heteroscedastic | 1.000 | 0.13574 m |

All scenarios pass the frozen 0.90 coverage and 0.14 m mean-width gates. This is
substantially more conservative than the rejected bootstrap methods.

On the sealed 162-record candidate, point RMSE is `0.0367423 m` and the interval
is `[0, 0.113529] m`. A 0.21 m error is rejected. The stable candidate-blind
report ID is `ab1a0d7cf154faa3`; reproduction is byte-identical.

## Authority boundary

The report states that finite-sample mathematics is valid under declared
assumptions and that the synthetic coverage audit passed. It separately states:

```text
physical_cluster_independence_verified=false
deployment_coverage_authority=false
simulation_eligible=false
hardware_approved=false
```

Analytical group IDs are not evidence of independent physical resets or trials.
Round 168 should define a checksum-bound trial/session/reset provenance contract
that downstream robot operators can populate without changing mathematics or
code.
