# Round 370: exact-lineage novel representation-loss accounting

## Result

**PASS — 10/10 preregistered gates.** Package 0.40.0 passes **43/43** native tests.
Canonical machine evidence is `data/round-370-novel-representation-loss.json`.

## Contribution

ABI v40 separates ABI v34's total local enclosure loss from representation loss newly
introduced along a temporal lineage. For current source set $X_k$, a reserved axis is
inherited only when an exact predecessor witness exists. If the predecessor coefficient
is $(g_Q,g_J)$ over width $w$, the current same-ID coefficient must equal

$$
(g_Q+w g_J,g_J).
$$

The current generator must also be a pure nonnegative axis. Same-ID creation,
enlargement, transformation, impurity, or negative magnitude is not subtracted. When ABI
v34 performs identity rather than reduction, nothing is subtracted because nothing was
discarded.

For witnessed inherited radii $R^Q_k,R^J_k$ and ABI v34 total discarded radii
$D^Q_k,D^J_k$, ABI v40 reports

$$
N^Q_k=D^Q_k-R^Q_k,\qquad N^J_k=D^J_k-R^J_k
$$

and accumulates

$$
L_Q^+=L_Q+wL_J+N^Q_k,\qquad L_J^+=L_J+N^J_k.
$$

This is conservative lineage accounting, not an exact volume measure.

## Evidence

With no inherited axes, ABI v40 reproduces every ABI v36 prefix exactly and reports a
maximum of $1.501375001991784\times10^{-8}$. A positive two-lineage fixture carries one
exact $10^{-12}$ pure Q-axis across four cells per lineage. ABI v40 charges it at each
order-zero origin, recognizes six downstream inherited occurrences totaling $6\times
10^{-12}$, and subtracts exactly that inherited radius while retaining all genuinely new
Q/J discard.

On ABI v38's nine-cell refined mesh, no reserved axis has an exact predecessor witness.
ABI v40 therefore subtracts zero and agrees exactly with ABI v36's refined maximum of
$2.0020937586836282\times10^{-8}$. This corrects an earlier unsafe prototype that treated
ID reuse as lineage and slightly underestimated loss.

The verifier independently reconstructs every ordered recurrence; keeps total enclosure
and novel lineage fields distinct; replays a true hybrid fixture; checks frame, unit,
cell, generator, and provenance binding; and exercises invalid hash, tolerance, nonfinite,
certificate, order, impure/negative remainder, capacity, shallow alias, and deep alias
failures atomically. Rebuilt source-set permutation, 32 byte-identical replays, fixed-
allocation inspection, C17 packaging, metadata, authority, and empirical timing pass.
Observed timing over 96 development-host calls was median 68,850 ns, p95 104,300 ns,
maximum 160,200 ns; this is not WCET evidence.

## Scientific consequence

Round 369's refinement regression is genuine for the tested construction, not primarily
an accounting duplicate. The new boundary creates or reshapes uncertainty generators,
and independent order reduction destroys additional correlation. Improving refinement
therefore requires a correlation-preserving representation mechanism.

## Claim boundary

This round establishes bounded exact-lineage novel-loss accounting for the tested affine
contract. It does not establish tightness, monotone refinement, convergence, arbitrary
coordinate covariance, stochastic calibration, WCET, hardware safety, deployment, or
execution authority. The project remains active.

