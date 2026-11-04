# Round 251: Hybrid Contact Persistence

Result: **PASS**, 10/10 gates.

This round introduces explicit state across observations. Each contact is
`separated`, `engaged`, or `retained`. Entry requires compatible gap, approach,
and an active instantaneous regime. Release requires compatible separation gap,
separating velocity, and an instantaneous `separate` regime simultaneously.
Between those thresholds, the state remembers the relation without inventing an
impulse.

The exact transition table and inclusive boundaries pass. One hundred noisy,
alternating observations produce one entry and no chatter release. A genuine
release followed by approach re-enters with age one. Time and step composition,
30-step deterministic replay, and four-contact permutation equivariance pass.
Malformed prior states and invalid hysteresis policies refuse.

Every temporal state has `impulses=None` and nongranting authority. This is
hybrid relational memory, not rigid-body integration, continuous collision
detection, a learned transition model, or hardware control.
