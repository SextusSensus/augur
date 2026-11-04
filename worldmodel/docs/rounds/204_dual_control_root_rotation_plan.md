# Round 204 Plan: Dual-Control Root Rotation and Recovery

## Question

Can a trust root change without turning one compromised key, one recovery
operator, or an older valid state into unilateral authority?

## Preregistered transition model

Let `e` be the last accepted trust epoch and `H(S_e)` the canonical hash of its
state. A candidate transition is admissible only when

`e' = e + 1`, `previous_state_hash = H(S_e)`, and `t >= activates_at`.

Normal rotation requires the current root signature plus at least two distinct
signatures from the three recovery controllers pinned in `S_e`. Emergency
recovery requires all three recovery-controller signatures, declares the old
root compromised, and does not accept an old-root signature as a substitute.
The new root identifier and key must differ from the old root.

## Adversarial gates

The harness must reject epoch rollback/skips, wrong predecessor hashes,
premature activation, unchanged roots, one-controller approval, duplicate
approval, an unknown controller, forged signatures, normal rotation without the
old root, and emergency recovery below unanimity. It must then use the rotated
root in Round 203 certificate/CRL resolution and keep all authority false.

## Boundary

Keys and identities are deterministic fixtures. This proves a transition
verifier, not secure custody, real incident recovery, trusted time, measurement
truth, model quality, physical safety, or deployment authority.
