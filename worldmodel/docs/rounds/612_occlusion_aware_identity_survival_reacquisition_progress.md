# Round 612 occlusion-aware identity survival and reacquisition: sealed progress

Status: sealed on 2026-08-17  
ABI: v257  
Package version: 2.16.0

ABI v257 carries every bounded ABI v256 identity history through missed observations
as an explicit predicted-only, stale, or retired state. Each track transition is a
recomputed ABI v253 persistence certificate. Reappearance is accepted only through
fresh ABI v254 association evidence bound to the surviving parent history; ambiguous
reappearance remains a causal alternative set rather than becoming an asserted
identity truth.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 347/347.
- Focused ABI v254--v257 association/identity chain passes 12/12.
- Two histories survive one and two missed scans as predicted-only, become stale at
  the declared age, and retire at the declared retirement boundary.
- Reacquisition restores fresh observed state without fabricating an observation;
  stale evidence and attempts to reacquire retired histories fail atomically.
- Ambiguous reacquisition yields two terminal mappings; those exact ABI v254 mappings
  feed ABI v255 causal branches and produce a robust proposal without selecting an
  identity truth or authorizing execution.
- Deterministic replay, immutable prior certificates, parent/detection ordering,
  common time translation, common rigid-frame rotation, and increasing-uncertainty
  non-authority pass.
- Sequence gaps, tampered nested certificates, stale detections, direct aliases, and
  retired-parent bypass fail closed.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 256 installed public headers match source; nine source headers remain internal.
- ABI v257 header SHA-256:
  `382D422C8E64E91391C63C8F183C77429E0BD81096F3D5F8C6458BA1DAB4EEED`.
- Metadata reports package 2.16.0 and occlusion/reacquisition ABI v257.

Score change: persistent environment 90% -> 94% (+0.40), multi-object dynamics 70%
-> 73% (+0.30), causal search 76% -> 78% (+0.16), perception integration 52% ->
57% (+0.25), end-to-end benchmarks 94% -> 96% (+0.08), and onboarding 88% -> 89%
(+0.02). Overall moves from 76.86% to **78.07%** (public shorthand 78%). Actual
training remains 2%; training and hardware milestones remain uncertified.

This is bounded structured-state persistence and association—not raw perception,
learned re-identification, appearance understanding, calibrated identity probability,
unbounded tracking, learned behavior, safety certification, hardware validation,
controller authority, or execution.
