# Round 462: exact current-time freshness

## Result

PASS. ABI v126 content-binds an ABI v125 proposal, a current clock observation, and a
canonical rational maximum-age policy. It computes age from integer ticks using the
proposal's exact clock scale and classifies the result as current, expired, or
upstream-abstained.

The decision uses an overflow-safe continued-fraction comparison rather than
floating-point cross multiplication. With a scale of one tenth second per tick and a
maximum age of one half second, the focused cases are

\[
4/10=2/5 < 1/2,\qquad 5/10=1/2,\qquad 6/10=3/5 > 1/2.
\]

The first two are current; the third is expired. Zero age is represented canonically
as \(0/1\). A broader exact-rational sweep also matched Python's arbitrary-precision
fraction ordering in every tested case.

## Evidence

- Native C/C++ suite: 129/129 passed.
- Focused ABI v126 verifier: all ten gates passed.
- Expiration and upstream abstention remain distinct typed states and both remove all
  action values.
- Current results preserve the minimax candidate, physical context, embodiment, action
  space, live-state identifier, feasible intervals, and statistical lineage.
- Crossed content identities, clock mismatch, backward time, noncanonical policy
  fractions, inconsistent parent arithmetic, hidden tails, reserved fields, and aliases
  reject atomically.

Machine-readable evidence is in
`data/round-462-exact-current-time-freshness.json`.

## Claim boundary

Freshness is proven only relative to the caller-supplied current tick, exact clock
scale, and maximum-age policy. The ABI does not authenticate the observation source,
prove physical oscillator accuracy or stability, validate IID assumptions, establish
safety, or authorize controller, policy, hardware, or execution activity.
