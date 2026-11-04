# Round 381 preregistration: semantic transition consumer

## Objective

Consume ABI v44 states through one declared linear Q/J transition and distinguish exact
semantic propagation from conservative coarsened reachability.

## Model

For duration $h$ and declared curvature-center input $k$, propagate

$$
\begin{bmatrix}q^+\\j^+\end{bmatrix}
=
\begin{bmatrix}1&h\\0&1\end{bmatrix}
\begin{bmatrix}q\\j\end{bmatrix}
+
\begin{bmatrix}\tfrac12h^2\\h\end{bmatrix}k.
$$

Each affine axis uses the same linear map. Exact inputs retain semantic IDs. Coarsened
inputs retain their explicit replacement IDs and semantic-loss status; the consumer may
certify geometric reachability but must not claim exact physical lineage. Abstained states
produce no transition.

## Gates

1. exact ABI v44 axes propagate with stable IDs and exact matrix arithmetic;
2. coarsened axes produce a conservative enclosure under the same map;
3. coarsened output cannot be labeled exact;
4. abstained input yields atomic no-transition status;
5. center, duration, units, frame, time, sensor, contact, and provenance bind;
6. output radii enclose an independent interval calculation with outward rounding;
7. source-axis and state order do not alter canonical results;
8. nonfinite duration/state, invalid status, duplicate IDs, capacity, evidence,
   certificate, and alias failures are atomic;
9. exact and geometric-only authority are distinguishable;
10. fixed allocation, deterministic replay, package/C17 surface, timing disclosure, and
    no robot execution authority.

## Claim boundary

Passing establishes one linear transition consumer. It does not establish nonlinear
dynamics, contact switching, learned causality, planning quality, WCET, or safety.

