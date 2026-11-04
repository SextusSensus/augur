# Round 338: joint-rate and acceleration feasibility

## Result

Accepted: **PASS, 9/9 preregistered gates**.

The sealed artifact is
`data/round-338-joint-rate-acceleration-feasibility.json`.

## Analytic certificate

ABI v8 certifies a declared duration for the linear path
`q(s)=q0+s(q1-q0)`. For constant progress it uses
`max |sdot|=1/T` and `max |sddot|=0`; for cubic smoothstep it uses
`max |sdot|=1.5/T` and `max |sddot|=6/T^2`. Consequently each joint contributes
the exact lower bounds `|dq| sv/vmax` and `sqrt(|dq| sa/amax)`. The certificate
reports their maxima, stable limiting-joint witnesses, ratios at the requested
duration, profile, units, identities, and independent velocity/acceleration
feasibility flags.

Independent formulas agree with native evaluation to exactly `0.0` maximum error.
All four rate outcomes `[pass/pass, fail/pass, pass/fail, fail/fail]` are observed.
The principal fixture has a `3.0 s` velocity bound, `sqrt(6) =
2.449489742783178 s` acceleration bound, and therefore a `3.0 s` joint bound.
Boundary, reversal, permutation, stable-tie, scaling, storage, invalid-input,
capacity, alias, deterministic-build, and ABI-v1-v7 preservation checks pass.

The ABI-v8 request/limit/rate/combined structures are `48 / 40 / 120 / 376`
bytes. Evaluation has a sampled `34.0 us` median and `43.985 us` p99. This is an
empirical distribution, not WCET.

## Claim boundary

This establishes analytic joint velocity and acceleration feasibility for the two
declared time parameterizations of linear joint paths, and composes that evidence
with Round 337 geometry. The result is proposal-only, hardware-false, and
execution-false. It does not establish torque feasibility, coupled rigid-body
dynamics, actuator thermal/electrical limits, contacts, arbitrary paths,
perception, middleware, WCET, hardware safety, deployment approval, or authority.
