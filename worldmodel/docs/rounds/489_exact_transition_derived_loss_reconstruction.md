# Round 489: exact transition-derived loss reconstruction

## Result

PASS. ABI v153 replaces the unexplained finite minimax score table with an auditable
derivation from dimensioned predicted physical-state intervals. For every selected
state channel, the evaluator computes

\[
d_k=\max(0,L_k-\hat L_k,\hat U_k-U_k),\qquad
C=\sum_k w_k\frac{d_k}{s_k}+c_{\mathrm{action}}.
\]

Predicted binary64 interval endpoints must round-trip bit-exactly through the declared
bounded dyadic fixed-point encoding. All multiplication, addition, normalization, and
rational reduction use checked integer arithmetic; overflow is rejected.

The focused fixture reconstructed all nine candidate-scenario cells exactly:

| Candidate | Scenario 11 | Scenario 12 | Scenario 13 |
|---|---:|---:|---:|
| 10001 | `1/2` | `5/1` | `1/1` |
| 20001 | `3/2` | `4/1` | `1/2` |
| 30001 | `2/1` | `6/1` | `1/1` |

The functional selected one dimensioned predicted channel with target interval
`[0,0]`, unit normalization `1`, weight `1`, and zero action regularizer. This is a
minimal verification fixture for the general 32-channel ABI, not a claim that a
single-channel objective is sufficient for robotics.

## Verification

- Native C/C++ suite: 156/156 passed.
- Focused ABI v153 verifier: all eight gates passed.
- Unavailable held-out model evidence, incomplete cell encodings, and a well-formed
  but unequal reconstruction produce distinct accepted abstentions.
- Noncanonical rationals, unit mismatch, crossed cells, nonexact endpoints, altered
  summaries, hidden identities, overflow, reserved fields, and output aliases reject
  atomically without modifying outputs.
- Repeated evaluation is byte-deterministic.
- Package version 1.53.0 exposes ABI v153.
- The installed-package C example configured, compiled, linked, and ran successfully.
- Installed and source ABI v153 headers are byte-identical (SHA-256
  `8BBFEED8C4AAFA52782655CE810D3607BC911F14AD459101B7F282E18B9F78EE`).

Machine-readable evidence is in
`data/round-489-exact-transition-derived-loss-reconstruction.json`.

## Claim boundary

Passing proves that this declared finite loss matrix is exactly reproducible from the
declared transition intervals and objective. It does not prove that the objective
captures the right task or preferences, that the transition model is true or causal,
that the finite regimes cover the real world, or that any action is safe or authorized
for execution.

