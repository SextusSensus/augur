# Round 424 preregistration: exact scenario measure

## Objective

Implement a proposal-only logical ABI v88 certificate that binds exact fixed-point
probability mass to every edge of a validated logical ABI v67 hybrid scenario tree and
derives exact leaf path masses.

## Mathematical contract

Let \(D>0\) be a shared integer denominator and let edge mass numerators be \(m_e\).
For every expanded node \(i\), require

\[
0 < m_e \le D,\qquad \sum_{e\in\operatorname{out}(i)}m_e=D.
\]

For a leaf path \(e_1,\ldots,e_d\), retain an unreduced exact rational

\[
P_\ell=\frac{\prod_k m_{e_k}}{D^d}.
\]

Products must be checked for unsigned-integer overflow. A node at maximum depth four can
emit a leaf after five edge factors, so the first bounded implementation requires
\(D\le 7131\). This is the largest integer satisfying

\[
D^5\le 2^{64}-1;
\]

indeed \(7131^5=18439629140666724651\), whereas \(7132^5\) exceeds `uint64_t`.
Leaf probabilities are reduced by the greatest common divisor for comparison and
reporting. Cross-leaf conservation is checked after lifting all leaf rationals to the
common denominator \(D^{d_{max}}\).

## Gates

1. accept a two-level four-edge tree with exact conditional masses and exact leaf sum one;
2. bind tree identity, provenance, topology, sorted edge IDs, and an ABI v87 tree digest;
3. derive leaf masses independently rather than trusting caller-provided leaf results;
4. preserve edge-order permutation identity;
5. reject missing, duplicate, unknown, zero, over-denominator, nonconserving, orphaned,
   overflow, stale-tree, and digest mutations atomically;
6. reproduce valid-tree and reachable-abstaining-tree measures without converting an
   abstaining physical tree into a valid one;
7. expose deterministic C17/package ABI v88 and pass the full dependency suite;
8. report no learned calibration, runtime, hardware, safety, or execution authority.

## Falsification rule

Any accepted measure whose outgoing masses do not conserve exactly, whose derived leaf
masses do not sum exactly to one, or whose topology can be rebound to a different tree
fails the round. Approximate floating-point agreement is insufficient.

## Claim boundary

Passing proves exact probability algebra for supplied masses on supplied validated trees.
It does not prove that the masses match reality, discover branches, learn dynamics,
select actions, or authorize deployment.
