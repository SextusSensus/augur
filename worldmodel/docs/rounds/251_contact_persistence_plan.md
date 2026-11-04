# Round 251 Plan: Hybrid Contact Persistence

Rounds 245-250 reason about one instantaneous contact solve. A physical world
model also needs explicit memory across time: a vanishing impulse at one sample
must not automatically erase a geometrically persistent contact.

Represent each contact with a hybrid memory phase:

- `separated`: no retained contact relation;
- `engaged`: geometry and approach support a current contact relation;
- `retained`: the instantaneous solver reports separation, but release hysteresis
  is not yet satisfied.

Initialization is explicit and contains no inferred contact. At each positive
time increment, a separated contact enters only when `gap <= enter_gap`, normal
velocity is no greater than `enter_velocity`, and the instantaneous regime is not
`separate`. An active contact releases only when all three release observations
hold: `gap >= exit_gap`, normal velocity is at least `exit_velocity`, and the
instantaneous regime is `separate`. Require `exit_gap > enter_gap` and
`exit_velocity >= enter_velocity`. Otherwise an active contact is `engaged` when
the instantaneous regime is active and `retained` when it is separate.

The tracker records `enter`, `release`, `retain`, `refresh`, or `none`, increments
per-contact age only while active, and advances a monotone step/time pair. It
stores no impulse and grants no action. Preregister exact transition-table tests,
boundary equality, no-chatter sequences, genuine release/re-entry, time-additive
composition, contact-permutation equivariance, deterministic replay, malformed
previous-state refusal, invalid-policy refusal, no-force provenance, and
nongranting authority. This round does not integrate rigid-body state or prove
continuous collision detection.
