# Round 165: Expanded Future Test and Cluster-Aware Uncertainty

Date: 2026-08-10  
Decision: accepted, 9/9 gates  
Training calls: 0

## Expanded sealed population

Four new analytical nine-step programs introduce new actions, initial states,
and causal-group IDs across both damping mechanisms. The test grows from 126 to
162 records and from 14 to 18 programs. Each rollout depth now contains 18
records from 18 causal groups. The combined 540-record corpus contains 60
programs; sealing repeats continuity, exact split, causal-group, and
resolution-grounded audits across 672 cross-role mechanism-matched pairs.

Reservation ID: `e249a7e8bbc896c1`.

## Cluster bootstrap

The frozen evaluator produces 90% percentile intervals from 512 deterministic
replicates. Each draw samples complete `causal_group_id` programs, never
individual rows. Publication requires at least 15 rows and eight clusters.
Aggregate, mechanism, contact, and all nine depth summaries pass these rules.

The dependence test duplicates every row inside every program. Row count changes
from 162 to 324, but the 18 sampling clusters, point estimates, and every interval
remain exactly identical. This verifies that repeated trajectory rows do not
create artificial sample size.

## Evidence and limits

- result: 9/9; training calls: 0;
- reportable depth cells: 9/9, each with 18 rows and 18 clusters;
- published summaries/metrics each: 14/4;
- report reproduction: byte-identical and candidate-blind;
- protocol mutation, overwrite, and private-lineage tampering: rejected;
- R154-R165 regressions: passed.

These are analytical causal groups, not independently collected trials. The
percentile intervals are descriptive: nominal 90% coverage has not been proven.
Serialized evaluation status therefore sets `coverage_calibrated=false`.
Eighteen clusters and two mechanisms remain small, and no learned-model,
simulation, hardware, or safety authority follows.

Round 166 should audit interval coverage over repeated synthetic populations
with known generating parameters, including skewed and heteroscedastic cluster
effects, before granting calibrated uncertainty authority.
