# Round 303: corrected contact-barrier covariance evidence

## Result

**PASS — 10/10 sealed gates. Tracked-contact nonpenetration is accepted.**

Round 302's planner, feedback, and barrier sources are hash-frozen. The corrected
evaluation distinguishes covariance of the safety decision from exact equality
of a nonsmooth active-contact coordinate.

Base and rotated worlds both select `force_+00`; every scenario has the same
nonpenetration truth value and finite nonnegative predicted gaps. The measured
gap discrepancy remains explicitly reported as `2.2490159e-5 m`, below the
preregistered `1e-4 m` diagnostic limit. It is not represented as exact gap
covariance.

All 40 low/high-mass feedback decisions remain jointly CLF- and contact-barrier
certified. Negative conservative gaps and physical failures abstain. Order,
replay, exact work, isolation, hashes, and nongranting authority pass. Round 302
remains preserved as historical negative evidence.

This accepts finite-scenario nonpenetration for already tracked solver contacts.
It does not establish precise frame-invariant gaps, unseen-object avoidance,
object shapes, swept-volume safety, delay robustness, hardware safety, or
execution authority.
