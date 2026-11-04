# Round 318: exact jerk-calibration representation

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-318-exact-jerk-calibration-representation.json`. Round 317 remains
immutable negative evidence at SHA-256
`a789df6d923323364ec57cc0c447486d16645015926152f5e01d6b0374063376`.

## Method and evidence

Calibration residuals are nonnegative 64-bit integer jerk quanta. The artifact
declares `jerk_quantum_rad_s3 = 1`. Conformal rank calculation uses integer
arithmetic, so rank 45 of 49 selects exactly `9,500,000` quanta. Only dispatch
converts the product to floating SI units, yielding exactly
`9500000.0 rad/s^3`.

The schema rejects booleans, fractions, negatives, and overflow. Canonical
serialization retains integer types, order statistics, calibration identity, and
coverage decisions. Record reversal produces the identical artifact. Held-out
coverage remains `0.92 / 0.91`; unknown groups abstain. The exact dispatched
bound reaches Round 316 unchanged: nominal geometry proposes while bounded-jerk
geometry abstains.

## Claim boundary

This establishes exact, reproducible grouped conformal calibration and dispatch
for declared integer-unit episode maxima. It does not show that episode jerk
values were correctly extracted from sensors, that deployment episodes are
exchangeable, or that hardware is safe or authorized.

