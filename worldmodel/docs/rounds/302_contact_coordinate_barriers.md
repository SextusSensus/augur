# Round 302: contact-coordinate safety barriers

## Result

**FAIL — 9/10 sealed gates. Promotion is withheld pending semantic correction.**

Scenario planning now exposes the contact solver's terminal gap coordinates.
All 40 low/high-mass feedback decisions remain feasible; every action satisfies
both the task Lyapunov inequality and solver-native nonpenetration. Negative
lower-confidence gaps and forced solver failures abstain. Corrected analytic
linearization audits, track/scenario provenance, deterministic order, replay,
bounded work, isolation, hashes, and nongranting authority pass.

The sole failed gate requires terminal gap values to be equal across rotated
world frames to `1e-14`. At an active nonsmooth contact boundary, the base gap is
approximately `1.9e-9` and the rotated gap `2.25e-5`. Both are nonnegative and
select the same `force_+00`; the initial tracked gap is exactly invariant.

This round remains negative. A source-frozen correction must evaluate covariance
of the safety decision and barrier truth value, while separately reporting the
near-boundary numerical gap discrepancy. It must not alter the solver or hide
the discrepancy.
