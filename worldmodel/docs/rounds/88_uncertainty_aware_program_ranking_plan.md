# Round 88 Plan: Uncertainty-Aware Program Ranking

Date preregistered: 2026-08-09  
Status at preregistration: no Round 88 rankings evaluated

## Question

Can the accepted ten-step world model rank fixed action programs by realized
physical utility on held mechanisms, while abstaining when uncertainty or
support makes the ranking unreliable?

## Candidate programs and goals

Use the 12 immutable Round 86 ten-action programs. For every context, evaluate
four terminal goals relative to the post-probe object position: forward 0.25 m,
forward-left and forward-right 0.20/0.10 m, and hold position.

The dimensionless terminal cost is squared position error divided by
`0.25 m`, plus `0.10` times squared terminal speed divided by `1 m/s`, plus
`0.02` times squared cumulative normal impulse divided by `1 N s`. Lower is
better. Oracle costs use recorded simulator outcomes; predicted costs use only
closed anchored model outputs.

## Uncertainty and support

Propagate the frozen Round 87 horizon-10 position/velocity marginal envelope
into a conservative first-order-plus-quadratic cost radius. Confidence is the
predicted best-to-second-best cost margin divided by their summed radii. A
ranking abstains if confidence is below a frozen threshold or if any candidate
program exits the Round 86 source support threshold.

Enumerate confidence thresholds `0, .25, .5, 1` on source contexts only. Require
at least 25% retention, 40% first-choice agreement, and normalized oracle regret
at most 0.20. Rank feasible thresholds by worst complete-friction regret, mean
regret, greater retention, then greater confidence. Open untouched outcomes
only after freezing the threshold.

## Comparisons and gates

Compare with the identically anchored observable-only fallback and a canonical
persistence tie-breaker. Acceptance requires exact immutable lineage; exact
192 context-goal groups and 2,304 candidate rankings; source-only threshold
selection; source and untouched retention at least 25%, agreement at least 40%,
normalized regret at most 0.20; untouched full-ranking Spearman at least 0.40;
at least 10% regret improvement over the observable fallback; strict support
and uncertainty abstention; finite dimensioned costs; refusals, deterministic
repeat, child-process reproduction, and unchanged upstream bytes.

## Boundary

Passing establishes offline action-program ranking authority on fixed simulated
candidates. It does not authorize online planning, action execution, policy,
hardware safety, or deployment.
