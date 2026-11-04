# Round 370 preregistration: novel representation-loss accounting

## Motivation

Round 369 showed that ABI v36 conflates inherited axis-box uncertainty with newly
destroyed correlation. ABI v40 will add a separate accounting certificate without
changing ABI v34 or ABI v36 semantics.

## Proposed mathematics

For extended source set $X_k$, let $R^Q_k,R^J_k$ be reserved remainder radii with an
exact predecessor witness. A shared ID alone is insufficient: if predecessor generator
$(g_Q,g_J)$ propagates over width $w$, the current generator must equal
$(g_Q+w g_J,g_J)$ exactly. Newly created, enlarged, or transformed same-ID axes are not
inherited. Let ABI v34 report total discarded radii
$D^Q_k,D^J_k$. Define novel loss

$$
N^Q_k=D^Q_k-R^Q_k,\qquad N^J_k=D^J_k-R^J_k,
$$

only when the current reserved generators are pure nonnegative axes, have that exact
dynamical lineage, and ABI v34's selected correlated generators exclude them. Directed
clamping may replace a tiny negative
roundoff residual by zero, but a materially negative result is invalid.

The new recurrence is

$$
L_Q^+=L_Q+wL_J+N^Q_k,\qquad L_J^+=L_J+N^J_k.
$$

Total discarded radii remain available unchanged for local enclosure. The new state
measures incremental representation damage along a lineage and does not claim to be an
exact reachable-set volume.

## Preregistered gates

1. zero inherited remainder reproduces ABI v36 accounting exactly;
2. exact dynamically inherited pure-axis remainder is not charged twice, while same-ID
   creation, enlargement, or transformation remains novel;
3. genuinely newly discarded correlated generators are charged once;
4. the recurrence is independently reconstructed for every ordered prefix;
5. total enclosure loss and novel lineage loss remain separately reported;
6. hybrid ambiguity remains an atomic abstention;
7. generator IDs, cell lineage, frame, units, and provenance bind every subtraction;
8. impure/negative remainder, underflow beyond tolerance, ordering, nonfinite,
   certificate, capacity, and alias failures are atomic;
9. source permutation and allowed sign representations preserve the new metric; and
10. deterministic replay, fixed allocation, rollback, package, C17, timing, and authority.

## Decision rule

Only if ABI v40 passes all gates may a later round replace ABI v39's descent objective
with the novel-loss metric. Round 370 itself will not claim iterative convergence.

## Claim boundary

Passing would establish bounded lineage-aware accounting for the tested affine reduction
contract. It would not establish tightness, convergence, arbitrary coordinate covariance,
stochastic calibration, WCET, hardware safety, deployment, or execution authority.
