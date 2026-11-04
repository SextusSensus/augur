# Round 415 dependency audit: ABI v59 dynamics witnesses

## Finding

The original ABI v59 certificate retained only derived force intervals and force limits.
It did not retain the interval mass matrix or bias, gravity, contact and disturbance
intervals used to compute those forces. A canonical verifier could therefore replay bytes
but could not independently verify symmetry, strict diagonal dominance, outward-rounded
force propagation or the claimed feasibility decision.

## Corrective action

The in-development ABI v59 certificate now retains, per active channel, the complete active
mass-matrix row and every additive interval. The native validator copies only validated
witnesses after checking finite ordered intervals, complete term presence, channel
bijection, matrix symmetry and strict interval diagonal dominance. Inactive matrix and
channel capacity remains canonical zero.

All downstream certificates embed ABI v59 by value and must be rebuilt. Canonical ABI v79
will be assigned only after the corrected native physics harness and complete dependency
suite pass.

## Compatibility boundary

Pre-correction development receipts cannot support canonical ABI v59 claims and are not
accepted for canonicalization. No stable external binary or hardware interface is claimed
for them. Logical ABI remains v59 because the physical computation is unchanged; the
receipt is strengthened to contain its previously omitted proof witnesses.
