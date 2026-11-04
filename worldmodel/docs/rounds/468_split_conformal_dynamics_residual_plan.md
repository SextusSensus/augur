# Round 468 preregistration: split-conformal dynamics residual inflation

## Objective

Use a finite calibration partition, separate from dynamics fitting and final evaluation,
to compute deterministic per-channel residual radii for ABI v129 interval predictions.
Inflate a new prediction's continuous intervals by those radii while preserving discrete
state semantics and all physical lineage. Separate the mathematical conformal theorem
from whether real-world exchangeability has been established.

## Preregistered gates

1. independently validate and content-bind the finite ABI v130 calibration audits and
   their exact timing receipts;
2. require mutually distinct fitting, calibration, and final-evaluation partition
   identifiers and reject duplicate calibration observations;
3. require compatible state schema, units, embodiment, action space, clock scale, and
   exact horizon within each declared calibration stratum;
4. define each continuous nonconformity score as the distance required to expand the
   predicted interval to contain the observed interval,
   \(r_i=\max(0,\hat l_i-l_i,u_i-\hat u_i)\);
5. compute the finite-sample split-conformal order statistic at the exact declared rank
   \(k=\lceil(n+1)(1-\alpha)\rceil\), refusing when that rank exceeds the available
   calibration sample count;
6. inflate continuous lower and upper endpoints outward with directed rounding and
   never fabricate a continuous radius for discrete contact state;
7. preserve candidate, transition, horizon, embodiment, action-space, clock, channel,
   and calibration-set content lineage in the resulting certificate;
8. distinguish empirical calibration-set containment from the conditional conformal
   theorem and record the exchangeability assumption explicitly rather than claiming it
   was observed or proven;
9. reject partition reuse, crossed lineage, mixed undeclared strata, malformed scores,
   noncanonical probability, overflow, nonfinite values, hidden tails, reserved fields,
   and aliases atomically;
10. expose deterministic C17 ABI v132 while denying observed exchangeability, marginal
    future coverage absent the assumption, simultaneous multichannel coverage, causal
    identification, model adequacy, safety, hardware approval, and execution authority.

## Claim boundary

Passing will implement the split-conformal calculation and its finite-sample rank
correctly. Its future marginal-coverage theorem is conditional on exchangeability of
calibration and future examples; software metadata cannot prove that the physical data
actually satisfy this assumption. Joint coverage across channels and distribution shift
remain outside the claim.
