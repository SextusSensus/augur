# Round 503 preregistration: presealed novelty-stratified replication audit

## Objective

Replace single-example novelty evidence with replicated evidence inside each
predeclared novelty stratum and compute exact finite-sample lower confidence bounds.
This prevents one successful novel task, regime, or embodiment from being presented
as robust transfer.

## Scientific object

Partition held-out endpoints by exact novelty mask `m in {1,...,7}`. For each
required stratum, preregister a minimum replication count `n_m`, an acceptance
probability floor `p_m`, and a one-sided error allocation `alpha_m`. After preserving
all results, observe `k_m` positive endpoints and compute the exact Clopper-Pearson
lower bound

```text
L_m = BetaInverse(alpha_m; k_m, n_m - k_m + 1),
```

with `L_m = 0` when `k_m = 0`. A required stratum is attained only when

```text
observed_count_m >= preregistered_count_m
and L_m >= p_m.
```

The family is attained only if every required stratum is attained. Error budgets
must satisfy `sum(alpha_m) <= alpha_family`.

## Required ABI resolution

ABI v167 will consume a content-bound ABI v166 certificate/summary and a presealed
novelty-stratum plan. The plan binds required masks, minimum counts, rational
probability floors, exact significance allocations, plan identity, provenance, and
seal. No floating-point comparison will determine acceptance.

## Preregistered gates

1. bind the complete ABI v166 evidence and complete novelty-stratum plan;
2. require every ABI v166 endpoint to enter exactly one stratum by its verified mask;
3. require unique, canonically ordered, nonzero required masks;
4. enforce preregistered replication counts without post-result endpoint removal;
5. compute exact one-sided binomial lower bounds using integer/rational acceptance
   boundary logic;
6. enforce the familywise significance budget and reject overspending;
7. preserve per-stratum positive, negative, total, boundary, and attainment results;
8. distinguish unavailable upstream evidence from certificate-capacity insufficiency;
9. reject missing strata, insufficient replication, duplicate plans, edited results,
   hidden fields, identity mismatch, and output aliases, and prove determinism;
10. deny representativeness of the novelty population, arbitrary-environment
    generalization, general robotics competence, safety, and execution authority.

## Planned fixtures

Use four required strata: task-only (`1`), regime-only (`2`), embodiment-only (`4`),
and composed-all (`7`), with multiple independent endpoints per stratum. Include one
stratum whose exact lower bound fails despite some successes. Test under-replication,
mask omission, significance overspending, endpoint deletion, and post-seal edits.

## Claim boundary

Passing will establish exact finite-sample lower bounds only for the predeclared
challenge strata and evidence sources. It will not prove that those strata sample a
representative deployment distribution or that the model generalizes safely to an
unbounded physical world.
