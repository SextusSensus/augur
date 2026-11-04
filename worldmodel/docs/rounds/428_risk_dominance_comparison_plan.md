# Round 428 preregistration correction: candidate risk context

## Witness audit

**INSUFFICIENT AS ORIGINALLY WRITTEN.** ABI v91 retains tree identity and terminal-loss
risk, but not candidate, embodiment, action-space, objective, or constraint-semantics
identity. Those fields cannot be inferred from a risk certificate alone. Direct
comparison would therefore permit semantically incomparable candidates.

## Corrected objective

Bind one proposal-only ABI v91 risk certificate back to its validated ABI v67 tree,
derive candidate, embodiment, and action-space identity from that tree, and attach explicit
objective and constraint-semantics identities. The resulting context certificate is the
required input to a later dominance comparator.

## Deferred ordering rule

Round 429 may declare candidate \(A\) strictly risk-dominates \(B\) only when both
conservative criteria prove

\[
E_A^+ < E_B^-\quad\text{and}\quad
CVaR_A^+ < CVaR_B^-.
\]

Reverse inequalities prove \(B\) dominates \(A\). All overlapping, crossed, or tied
intervals are indeterminate. Chance-constraint admissibility is a prerequisite and may
exclude a candidate, but must not be traded against lower loss.

## Corrected gates

1. bind the full ABI v91 risk identity and matching ABI v67 tree identity;
2. derive candidate, embodiment, action-space, clock-domain, and tree provenance from the
   validated tree rather than caller duplication;
3. require nonzero objective and constraint-semantics identities and preserve them;
4. reject stale risk/tree identity, abstaining trees, zero/duplicate context identities,
   and semantic mutations atomically;
5. expose deterministic C17/package ABI v92 and pass the full dependency suite;
6. retain no comparison, policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing proves a complete comparison context for one supplied candidate risk. It does not
compare candidates, calibrate predictions, train a policy, or command a robot.
