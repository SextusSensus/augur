# Round 317: grouped angular-jerk bound calibration

## Result

Withheld: **FAIL, 9/10 preregistered gates**.

The sealed artifact is `data/round-317-angular-jerk-bound-calibration.json`.
Round 316 remains accepted at 10/10.

## Passing evidence

The grouped split-conformal implementation uses the exact finite-sample rank
`min(n, ceil((n+1)(1-alpha)))`; the arm group selects rank 45 of 49. Calibration
reads 98 calibration IDs and no sealed-evaluation IDs. Held-out group coverage is
`0.92` and `0.91`; the corresponding 95% Clopper–Pearson intervals are
`[0.84844, 0.96483]` and `[0.83602, 0.95802]`. Bounds are monotone with requested
confidence. Unknown embodiment/regime pairs abstain. The supported arm bound is
passed unchanged into Round 316, changing a nominal proposal into safety
abstention. Replay, permutation invariance, overlap rejection, hashes, finite
work, and non-granting authority pass.

## Failed exactness gate

The declared arm fixture intended an exact bound of `9,500,000`, but binary
floating construction through `numpy.linspace` produced
`9,500,000.000000002`. The rank is correct and the physical difference is
negligible, but the preregistered exact-bound gate must remain failed. Changing
the tolerance after evaluation would invalidate the sealed protocol.

Round 318 will construct fixture jerk values as integer quanta, preserving exact
ordering and representation before conversion to floating SI values.

## Claim boundary

This round supports the grouped calibration machinery, marginal coverage audit,
data-role isolation, and safety dispatch, but exact canonical fixture reproduction
is withheld. It does not establish deployment exchangeability, conditional
coverage, real-hardware validity, safety approval, or authority.

