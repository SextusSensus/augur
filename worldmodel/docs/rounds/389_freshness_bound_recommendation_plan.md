# Round 389 preregistration: freshness-bound recommendation envelope

## Objective

Bind an ABI v52 proposal to a particular observation/evidence epoch and a finite validity
interval, so a previously valid physical-world recommendation cannot be presented as
current after its supporting state has expired.

## Mathematical contract

For observation time `t_obs`, evaluation time `t_eval`, and nonnegative horizon `H`, the
proposal is current exactly when

`t_obs <= t_eval <= t_obs + H`,

with subtraction-based checked arithmetic used in the implementation to avoid timestamp
overflow. Equality at both closed boundaries is valid. A future observation, expired
horizon, overflow-risk input, or mismatched episode/state/evidence binding must abstain.

## Gates

1. bind episode, state, observation, evidence, recommendation, and clock-domain IDs;
2. accept the exact lower and upper time boundaries;
3. abstain one tick beyond the upper boundary and before the observation;
4. reject noncanonical/overflow-risk timing inputs atomically;
5. replay and byte-bind ABI v52;
6. preserve the candidate and objective only while current;
7. expired proposals cannot be refreshed by changing evaluation time alone;
8. deterministic, fixed-allocation, C17/package surface;
9. retain explicit false runtime, hardware, and execution authority;
10. disclose timing assumptions and claim boundary.

## Claim boundary

Passing will prove only that a proposal is bound to current evidence under a declared
clock-domain and finite horizon. It will not prove controller stability, task success,
hardware approval, command validity, synchronization between unrelated clocks, or
execution authorization.
