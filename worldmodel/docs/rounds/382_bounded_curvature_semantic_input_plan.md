# Round 382 preregistration: bounded curvature semantic input

## Objective

Extend the semantic transition contract with a separately certified bounded curvature
input whose ID, center, radius, units, frame, time support, sensor/contact identity, and
provenance are explicit.

## Model

For $k=\bar k+g_k\xi_k$, append one propagated semantic axis

$$
g_k^{qj}=\begin{bmatrix}\tfrac12h^2g_k\\hg_k\end{bmatrix}
$$

to the transformed state. The curvature ID must remain distinct from every state-axis ID.
If consumer capacity cannot accept the new axis, exact policy abstains and box policy may
coarsen only with an explicit receipt.

## Gates

1. curvature center and radius reproduce the frozen cell interval;
2. the new Q/J axis matches the Taylor map exactly;
3. curvature semantic ID remains stable and collision-free;
4. exact capacity negotiation accounts for the added axis;
5. lower capacity abstains or coarsens explicitly;
6. output geometry encloses independent interval Taylor propagation;
7. time support, units, frame, sensor, contact, and provenance bind;
8. zero/negative/nonfinite radius, ID collision, capacity, evidence, certificate, and alias
   failures are atomic;
9. state/axis storage permutations preserve canonical results;
10. fixed allocation, deterministic replay, package/C17 surface, timing disclosure, and
    no execution authority.

## Claim boundary

Passing establishes one bounded curvature input under a constant-over-step Taylor model.
It does not establish temporal curvature persistence, snap bounds, arbitrary dynamics,
WCET, or safety.

