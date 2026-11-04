# Round 199 - Sealed Novelty Integration Experiment Plan

## Proposal stage

A reproducible Round 198 novelty candidate may enter an experiment only when its
context records form exactly one connected component, remain disconnected from
all old components, and increase the frozen topology component count by exactly
one. Known, novelty, and future evaluation datasets are bound by SHA-256 before
evaluation. The proposal does not modify support.

## Sealed evaluation

Use three independently reported regions: old component 0, old component 1, and
the novel component. Require at least 100 evaluation records per region and
family-wise `alpha = 0.05`.

For each old component, with paired bounded loss difference
`d = L_integrated - L_baseline` in `[-1,1]`, require

`mean(d) + sqrt(2 log(3 / alpha) / n) <= 0`.

For the novel component, with integrated loss in `[0,1]`, require

`mean(L_integrated) + sqrt(log(3 / alpha) / (2 n)) <= 0.20`.

Every region must preserve observed causal-effect direction. Integrated safety
bounds may not be smaller than old bounds on old support and may not be smaller
than the preregistered minimum on novel support. No pooled statistic may replace
a failed region.

## Authority boundary

The evaluator must differ from the proposer and novelty reviewer. Passing marks
only a sealed analytical integration experiment as accepted. It does not apply
the integration, expand runtime support, retrain, activate, command, simulate,
or approve hardware.
