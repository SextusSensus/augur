# Round 192 - Support-Aware Causal Transport Plan

## Question

Do the Round 191 candidate's intervention effects remain accurate in held-out
robot and virtual contexts, and can the system distinguish supported transport
from extrapolation?

## Similarity coordinates

Each context is represented by dimensionless physical coordinates:

- mass ratio relative to the source reference;
- friction coefficient;
- characteristic geometry ratio;
- actuator-load ratio.

A source-context contract freezes an axis-aligned support envelope before target
evaluation. Target context identities must be disjoint from source identities.
Passing inside this envelope cannot authorize predictions outside it.

## Transport estimand

For mechanism `m`, domain `q` (robot or virtual), and held-out context `i`, use

`e_(m,q,i) = min(|tau_candidate - tau_observed| / epsilon_y, 1)`.

For `K` mechanism-domain strata, require the simultaneous one-sided bound

`mean(e) + sqrt(log(K / alpha) / (2 n)) <= 0.20`,

with at least 100 held-out contexts per stratum, complete physical-direction
retention, at least two embodiment families per domain, and no source/target
identity overlap. Any out-of-envelope target causes abstention and prevents a
transport qualification.

## Boundary

This is analytical held-context evidence. Axis-aligned support is only a first
transport approximation and does not establish real-world causal invariance,
coverage of coupled context variables, hardware equivalence, or deployment
authority. Candidate predictions remain shadow-only and cannot select actions.
