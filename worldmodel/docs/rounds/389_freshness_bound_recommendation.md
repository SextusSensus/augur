# Round 389: freshness-bound recommendation envelope

## Result

**PASS.** ABI v53 binds an ABI v52 proposal to an episode, state hash, observation,
evidence record, clock domain, and finite closed validity interval.

## Evidence

- for observation tick `100` and horizon `10`, ticks `100` and `110` are current;
- ticks `99` and `111` return explicit abstention receipts with no candidate;
- current age is derived by checked unsigned subtraction;
- a horizon whose endpoint would overflow is rejected atomically;
- zero episode, state, observation, evidence, or clock-domain identities fail atomically;
- ABI v52 certificate tampering fails replay atomically;
- stale and current evaluations produce distinct, time-bound receipts;
- runtime-active, hardware-approved, and execution-authorized remain false;
- package 0.53 advertises ABI v53; native/C17 suite passes 56/56.

Implementation: `native/worldmodel_fresh_recommendation.cpp`. Verifier:
`experiments/389_fresh_recommendation_harness.py`. Machine receipt:
`data/round-389-fresh-recommendation.json`.

## Timing assumptions

Times and horizons are unsigned ticks in one explicitly identified monotonic clock domain.
The valid set is the closed interval `[t_obs, t_obs + H]`; a zero horizon therefore
permits only exact equality. ABI v53 does not translate or synchronize clock domains.

## Claim boundary

ABI v53 proves freshness only relative to caller-supplied, replay-bound identities and
one clock domain. It does not independently observe the robot, prove that the live state
still has the declared hash, validate a controller, approve hardware, or authorize a
command.

