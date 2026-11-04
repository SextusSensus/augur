# Round 363: joint residual-derivative affine sets

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-363-joint-residual-derivative-set.json`; package 0.33.0 passes
**36/36** native tests.

## Joint representation and witness

ABI v33 represents $(Q,J)$ as $x=c+G\xi$, with shared coefficients
$\xi\in[-1,1]^p$ and at most four generators. For cell width $w$ it applies

$$
x^+=\begin{bmatrix}1&w\\0&1\end{bmatrix}x+
\begin{bmatrix}\frac12w^2\\w\end{bmatrix}K.
$$

Containment is certified constructively: each predecessor generator ID must reappear
with its exact transformed vector, the curvature generator must appear separately, and
the successor center must equal the propagated center. Additional successor generators
are symmetric slack. A different but equivalent generator basis can fail this
sufficient test; failure means not certified, not disjoint.

Each affine set is also bound to its ABI-v31 cell: generator absolute sums exactly
recover the declared $Q,J$ marginal boxes, and curvature center/radius recover the
declared $K$ interval. This binding was added during the verifier audit to prevent a
valid but unrelated affine set from floating free of the physical transaction.

## Evidence

Zero-generator one-cell evidence preserves nested ABI v32. Analytic transformed
generators and exhaustive shared coefficients in $\{-1,0,1\}$ reproduce successor
samples. A correlated diagonal generator excludes the opposing-sign Cartesian box
corner. Basis-certificate insufficiency and true center inconsistency are reported as
separate negative controls.

Generator mutation, curvature mismatch, cell-hull mismatch, duplicate IDs, frame,
units, provenance, nonfinite, capacity, and aliases fail atomically. A direct ABI-v33
velocity-threshold fixture abstains. Identity permutation, common-basis covariance, 32
byte replays, allocation/package/C17 checks, five downstream rollback injections, and
36 native tests pass.

## Claim boundary

This establishes bounded affine-set propagation and one sufficient containment
witness. It does not establish exact general zonotope containment, optimal generator
bases, lossless order reduction, global trajectory existence, derivative truth,
convergence, event timing, WCET, hardware safety, deployment, or execution authority.
The overall project remains open.
