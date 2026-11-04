# Round 106 Plan: Nonlinear Contact Geometry

Date preregistered: 2026-08-09  
Status: physical variables, nested bases, grid, and gates frozen; no fit or external audit evaluated

## Frozen substrate

Reuse Round 105's reset-isolated 576 groups and 6,912 rows exactly. The probe and
task episodes remain separated; all coverage, identity, reset, lineage, and
authority gates remain unchanged. Refit the frozen Round 101 absolute model in
each source friction fold. No goals enter model inputs.

## Geometry-aware residual bases

Let `r` be robot minus object position, `R` the sum of object half-side and
pusher radius, `n=-r/||r||` the pusher-to-object radial direction, and `t` its
orthogonal tangent. Define signed surface gap `g=||r||-R`, radial/tangential
object velocity, and radial/tangential commanded displacement per future step.

Three nested bases are preregistered:

1. `radial`: signed gap, radial/tangential velocity, and aggregate radial,
   tangential, positive-closure, separation, and effort summaries;
2. `contact_hinge`: add per-step cumulative closure hinges
   `max(0, closure_k-g)` and remaining-gap hinges;
3. `contact_time`: add bounded time-to-contact derived from positive radial
   relative speed, capped at `2 s`, plus early/late contact opportunities.

State ablation removes gap, radial/tangential velocity, hinges, and time-to-
contact while retaining action summaries. Mechanism conditioning interacts the
six named observable probe coordinates only with positive closure, contact
hinges, radial effort, tangential slip, and time-to-contact—not with every raw
feature.

## Selection

Cross three bases, ridge `{10,100}`, and absolute weight `{0.1,1}` for twelve
candidates. Require source physical error at most `0.50` and paired state and
mechanism ablation degradation at least `10%`. Select feasible candidates by
worst whole-friction regret, aggregate regret, physical error, nested basis
order, absolute weight, and ridge. An empty feasible set rejects.

Open interpolation once after freezing and retain exact antisymmetry, cycle
closure, physical, regret, Spearman, refusal, and independent reproducibility
gates. Passing remains limited to offline four-step planar simulation.
