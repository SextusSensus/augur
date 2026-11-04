# Round 107 Plan: Sparse Mechanism–State–Action Contact Effects

Date preregistered: 2026-08-09  
Status: interaction sets and penalties frozen; no fit or external audit evaluated

## Frozen components

Reuse the exact reset-isolated Round 105 rows and Round 106 `contact_time`
state/action basis with absolute-consistency weight `1`. Preserve all episode,
coverage, population, physical, dependence, ranking, and reproducibility gates.
Goals remain absent from the learned model.

## Sparse causal products

Use the six named mechanism coordinates from the observable probe. Three nested
sets are preregistered:

1. `closure`: interact each mechanism coordinate with gap-weighted positive
   radial closure and radial-velocity-weighted closure;
2. `contact`: add tangential-velocity-weighted slip, cumulative contact hinge,
   and remaining-gap interaction;
3. `contact_time`: add early/late contact opportunity and bounded minimum
   time-to-contact interactions.

These are the only three-way terms. Their coefficients receive a separate,
stronger ridge penalty from `{100,1000}`; the existing base/contact-time block
uses `{10,100}`. This yields twelve candidates. Full and no-state/no-mechanism
models use matched block penalties.

Candidate feasibility requires source physical error at most `0.50` and at
least `10%` state and mechanism pair-error degradation. Among feasible models,
minimize worst whole-friction regret, source regret, physical error, nested-set
order, base ridge, then three-way ridge. Open interpolation once after freezing.

Passing would authorize only offline, four-step, goal-independent physical
effect prediction and analytic ranking in the reset-isolated planar simulator.

## Sealed-row execution

Before fitting, deterministically regenerate the Round 105 rows once, validate
its reset/population/coverage contract, serialize canonical rows with a SHA-256
identity, and use that immutable artifact for every candidate, ablation, and
fresh-process reproduction. Round 105 already established independent simulator
reproduction; Round 107 is model-only and must verify the sealed-row digest
rather than replay identical physics for each process.
