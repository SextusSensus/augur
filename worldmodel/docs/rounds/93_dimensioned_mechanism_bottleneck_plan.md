# Round 93 Plan: Dimensioned Mechanism Bottleneck

Date preregistered: 2026-08-09  
Status: source-only representation exploration complete; no Round 93 external
outcome has been opened

## Motivation

Round 92 proved causal decision dependence but missed global pair-error
dependence. An attempted scalar effective-friction decoder was rejected during
source-only exploration because it worsened both metrics and because the Round
82 checkpoint lacks executable decoder coefficients. The probe fingerprint is
therefore treated according to its published physical schema, not relabeled as
a stored friction estimate.

For the selected one-transition probe, all eight interquartile-range channels
are identically zero. Of the eight median channels, dissipation and prior-contact
are constant. Freeze the remaining six named coordinates: signed speed decay,
action tracking, path efficiency, velocity change per impulse, impulse per
action speed, and lateral response. Their units and ordering are inherited from
the immutable Round 82 probe schema.

## Model and isolation

Reuse the exact Round 92 matched-intervention population, source/external split,
near-tie margin, cost floor, action descriptor, and forbidden-field policy. The
score contains exact ordered actions and goal/action terms, then adds both
mechanism/action and mechanism/goal/action products. Pair differences remain
exactly antisymmetric. The observable ablation receives actions and goals only;
the goal-interaction ablation receives mechanism/action but not the triple term.

Select ridge and confidence solely with five whole-friction source folds. The
untouched interpolation outcomes are opened once after freezing.

## Gates

- exact Round 92 and Round 82 lineage, population, intervention variation,
  oracle isolation, and observable invariance;
- exact six-coordinate schema selection and proof that excluded IQR channels
  are zero for this one-transition probe population;
- exact antisymmetry and zero self-difference;
- source and untouched retention at least 25%, agreement at least 45%, regret
  at most 0.15, and untouched Spearman rho at least 0.40;
- observable ablation worsens held-source pair RMSE, source regret, and untouched
  regret by at least 10% each;
- removing the mechanism/goal/action interaction worsens held-source pair RMSE
  by at least 2%;
- strict refusals, finite outputs, immutable inputs, no external selection, and
  independent-process reproducibility.

Passing authorizes only offline, fixed-candidate, simulated ranking conditioned
on a six-coordinate causal physical fingerprint. It does not authorize online
replanning, action execution, policy learning, hardware probing, or deployment.
