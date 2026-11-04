# Round 84 Plan: Factorized Latent-Conditioned Transition

Date preregistered: 2026-08-09  
Status at preregistration: no Round 84 fit or evaluation executed

## Hypothesis

Round 83's useful causal latent failed because one shared linear head conflated
continuous mechanics with discontinuous contact occurrence. Factorized heads,
bounded latent interactions, and robust blending should retain the mean benefit
without sacrificing a held mechanism.

## Frozen population and isolation

Reuse exactly Round 83's causal post-probe population: 1,680 source and 1,008
untouched transitions. Hold out complete source friction values. No external
record may affect feature, ridge, threshold, or blend selection. Round 75 is an
immutable fallback.

## Candidate family

- Observable baseline: standardized ridge on the Round 83 observable features.
- Continuous latent head: separate ridge prediction of displacement, velocity,
  and impulse using observable features, the 16-dimensional probe latent, and
  bounded interactions between latent coordinates and action, relative
  geometry, object speed, and history depth.
- Robust blend: enumerate `0, .25, .5, .75, 1` between baseline and latent
  continuous predictions. A blend is feasible only if no held-friction fold
  degrades more than 1%; rank by worst fold, mean error, then smaller latent
  reliance.
- Contact head: class-balanced logistic regression with separately selected
  ridge and threshold. Contact is not included in continuous aggregate fitting.

## Acceptance gates

Require exact lineage and population, sealed external roles, a feasible robust
blend, at least 3% source mean aggregate improvement, no source fold worse than
1%, at least 3% untouched aggregate improvement, no untouched quantity worse
than 3%, worst source-fold contact balanced accuracy at least 0.65, untouched
contact balanced accuracy at least 0.70, at least 5% degradation when the
causal latent is removed, and strict refusal/reproducibility/immutability.

The aggregate combines normalized continuous errors and contact error exactly
as in Round 83. Thresholds cannot change after execution.

## Claim boundary

Passing establishes factorized causal-latent teacher-forced transition
authority only on post-probe factorial simulation. Recursion, planning, policy,
real-probe safety, hardware, and deployment require later audits.
