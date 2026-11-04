# Round 489 preregistration: exact transition-derived loss reconstruction

## Objective

Derive every rational minimax loss from its bound physical transition hypothesis and
a declared dimensioned loss functional. Replace unexplained matrix entries with an
auditable computation over predicted next-state intervals.

For channel `k`, use a worst-case interval violation relative to an acceptable target
interval:

\[
d_k=\max\left(0,\;L_k-\hat L_k,\;\hat U_k-U_k\right),
\qquad
C=\sum_k w_k\frac{d_k}{s_k}+c_{\mathrm{action}}.
\]

Here `s_k` carries the channel's physical unit, making each weighted term
dimensionless. All operands used by the evaluator are exact, bounded fixed-point
rationals that must round-trip to the binary64 transition endpoints.

## Preregistered gates

1. independently validate and content-bind ABI v152 model evidence, ABI v151
   transition binding, the original transition hypotheses, and ABI v149 loss matrix;
2. content-bind one ordered loss-functional definition per cost-semantics ID, with an
   explicit target interval, positive normalization scale, nonnegative weight, and
   channel key/unit for every selected state quantity;
3. require every binary64 predicted endpoint used in loss evaluation to have an exact
   bounded dyadic fixed-point representation and verify bit-exact round-trip;
4. compute each channel's worst interval violation and normalized weighted penalty
   using checked integer arithmetic, rejecting every overflow rather than saturating
   or rounding silently;
5. add an exact nonnegative candidate-action regularizer and reduce the resulting
   signed rational loss canonically;
6. reconstruct every active candidate-scenario matrix cell and require exact equality
   with its ABI v149 numerator and denominator;
7. preserve per-cell transition identity, functional identity, channel contribution
   identities, reconstructed loss, and exact equality result;
8. certify finite transition-derived loss reconstruction only when all active cells
   match; return distinct accepted abstentions for unavailable model evidence,
   incomplete functional coverage, or a well-formed but unequal reconstructed matrix;
9. reject crossed cells, duplicate functional channels, unit mismatches, nonexact
   endpoint encodings, negative scales or weights, arithmetic overflow, noncanonical
   rationals, hidden fields, altered summaries, reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v153 while denying objective validity, preference
    correctness, dynamics truth, causal identification, real-world completeness,
    safety, controller authority, hardware approval, and execution authority.

## Claim boundary

Passing will prove that the finite minimax matrix is exactly reproducible from the
declared transition intervals and declared dimensioned objective. It will not prove
that the objective encodes the right task, that the transition predictions are true,
or that the selected action is safe.
