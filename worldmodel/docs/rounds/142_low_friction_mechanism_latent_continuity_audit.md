# Round 142: Low-Friction Mechanism-Latent Continuity Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 6/6 gates passed**  
Evidence: `data/round-142-low-friction-mechanism-latent-continuity-audit.json`  
Evidence SHA-256: `b942b61d514567f273052ba068f28bbece52984351bb7f57a282054f868d0eaf`

Round 142 evaluates 21 friction values from `0.15` through `0.25` under all six
solver settings. It records the complete 16-dimensional mechanism fingerprint
and the dimensioned transition produced by one fixed fast-push identification
probe. Two fresh 126-case processes are byte-identical at SHA-256
`68fd5e61c33ee2e577dd9300b0cf3cc7e70fe183dc93909b52897c1c20c91350`.
Iteration changes produce exactly zero latent and probe error.

The physical response is not uniformly smooth in nominal friction. The largest
latent jump is `0.040841` between `0.210` and `0.215` for cone-on contact, while
the largest probe-outcome jump is `0.042986` between `0.195` and `0.200` for
cone-off contact. At that latter boundary the latent jump is only `0.014273`.
Cone-off support distance also changes non-monotonically: its mean rises from
`3.68361` at `0.18` to `6.23372` at `0.22`, then falls to `3.81675` at `0.225`.

This rejects scalar friction distance as a sufficient support coordinate. The
fingerprint is deterministic, but both it and its underlying intervention can
cross contact-mode boundaries. Consequently the Round 141 failure is not
evidence of a malformed latent alone, and simply adding uniformly spaced
friction samples is not a principled repair. The next source set must cover
observable intervention-response regimes while retaining cone formulation as
an explicit mechanism coordinate.

No outcome model, controller, goal-conditioned policy, or transfer target was
used to select this conclusion. The accepted authority is diagnostic only.

