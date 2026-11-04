# Round 495: exact binomial replication-coverage test

## Result

PASS. ABI v159 evaluates a preregistered one-sided binomial tail using fixed-capacity
multiprecision integers. No probability is rounded or evaluated in floating point.

For `C=3`, `N=4`, and `p_0=1/2`, it reconstructed

\[
P_{1/2}(X\ge3)=\frac{\binom43+\binom44}{2^4}=\frac5{16}.
\]

At `delta=1/2` the test passed. At the exact equality `delta=5/16`, it also passed
according to the preregistered equality rule. At `delta=1/4`, the nonsignificant
result remained a valid negative result. The all-success boundary produced `1/16`.

## Verification

- Focused ABI v159 verifier: all eleven gates passed.
- Native C/C++ suite: 162/162 passed.
- Four distinct accepted abstentions cover unavailable replication evidence,
  insufficient trials, empirical coverage below the floor, and insufficient exact
  arithmetic capacity.
- Invalid/noncanonical rationals, tail-direction change, post-hoc floor change,
  altered upstream summary, reserved fields, and aliases reject atomically.
- Package version 1.59.0 exposes ABI v159.
- Independent installed-package consumer compiled, linked, and ran with hardware
  and execution authority disabled.
- Installed and source ABI v159 headers are byte-identical (SHA-256
  `6FFCFA45E80F41F52C5738043ADF50611429A29148F14FB711E99D7DDBFEABD6`).

Machine-readable evidence is in
`data/round-495-exact-binomial-replication-coverage-test.json`.

## Claim boundary

Passing proves only the exact conditional binomial-tail calculation and its declared
decision. Bernoulli sampling, independence, identical distribution, population
representativeness, future coverage, transport, causal correctness, model truth,
safety, hardware approval, controller authority, and execution authority remain
unproven.

