# Round 365 preregistration: reduced-set transition containment

## Motivation

ABI v34 bounds generator count but explicitly does not preserve ABI v33's exact
shared-generator transition witness. The next layer must decide whether propagation of
a reduced predecessor is conservatively contained by the declared reduced successor,
without treating generator-name mismatch as physical disjointness.

## Frozen witness

For cell width $w$, propagate predecessor center and generators with

$$
A(w)=\begin{bmatrix}1&w\\0&1\end{bmatrix},\qquad
b(w)=\begin{bmatrix}\frac12w^2\\w\end{bmatrix}.
$$

Treat every predecessor generator and the curvature interval generator as a named
generator. A generator is matched only if the successor contains the same nonzero ID
with exactly its propagated vector. Sum the absolute $Q$ and $J$ components of every
unmatched propagated generator into residual radii $(\rho_Q,\rho_J)$.

The successor's two remainder IDs are taken from its replayed ABI v34 source. They must
identify a pure Q-axis generator $(R_Q,0)^T$ and a pure J-axis generator $(0,R_J)^T$ in
the reduced successor. Certification requires exact propagated center equality and
$R_Q\ge\rho_Q$, $R_J\ge\rho_J$. Exact ABI v33-style transitions need no remainder
budget because all named generators, including curvature, match constructively.

This interval-hull residual test is the frozen sufficient witness. It may return
`not certified` for true containment it cannot prove; it must not equate that outcome
with disjointness.

## Preregistered gates

1. exact ABI v33 transitions remain certified;
2. valid ABI v34 box-reduced transitions are conservatively certified;
3. exhaustive predecessor and curvature corner propagation is enclosed;
4. insufficient witness and true noncontainment are distinguished;
5. center, preserved-ID, residual, and cell-width mutations are detected;
6. hybrid ambiguity remains an atomic abstention;
7. nested ABI v34/cell/frame/unit/provenance binding;
8. capacity, nonfinite, duplicate, and alias atomic failure;
9. source permutation and representation invariance within declared limits;
10. rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish one sufficient conservative transition-containment witness, not
exact general zonotope inclusion, minimal successor sets, global trajectory existence,
derivative truth, WCET, hardware safety, deployment, or execution authority.
