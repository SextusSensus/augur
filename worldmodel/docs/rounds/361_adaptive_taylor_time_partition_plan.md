# Round 361 preregistration: adaptive Taylor time partition

## Motivation

ABI v30 shows that local cubic remainder width can shrink under temporal subdivision,
but it evaluates one global derivative contract. Round 361 will define a bounded list
of contiguous time cells, each with independently certified capture Taylor data and
curvature enclosure, and compose their gap increments sequentially.

## Required semantics

- cells form a gap-free, overlap-free partition of every admissible elapsed interval;
- each cell begins from the previous cell's interval state and derivative enclosure;
- event-ambiguous cells cause whole-transaction abstention rather than endpoint
  extrapolation;
- the fixed maximum cell count preserves bounded memory and execution;
- refinement is caller supplied or deterministically bounded; no unproved adaptive
  convergence claim is permitted.

Cells use relative age coordinates. For a certified elapsed interval
$D_t=[d^-,d^+]$, identity cells are ordered contiguous intervals
$[a_m,b_m]$ that cover $[0,d^+]$. Cell $m$ is evaluated for the conservative local
duration interval

$$
H_m=[\operatorname{clamp}(d^- -a_m,0,b_m-a_m),
     \operatorname{clamp}(d^+ -a_m,0,b_m-a_m)].
$$

The terminal gap is the ABI-v25 baseline plus the Minkowski sum of each cell's local
Taylor increment over $H_m$. This loses cross-cell duration dependency but soundly
encloses a horizon inside any cell. With one cell $[0,d^+]$, $H_0=D_t$, giving exact
ABI-v30 reduction.

## Preregistered gates

1. exact equivalence to ABI v30 for one cell;
2. analytic multi-cell quadratic trajectory composition;
3. enclosure under elapsed-time uncertainty crossing cell boundaries;
4. monotone local remainder-width diagnostic under valid refinement;
5. gap/overlap/wrong-order partition negative controls;
6. hybrid event ambiguity causes atomic abstention;
7. cell identity, epoch, frame, derivative-order, provenance, validity binding;
8. capacity/malformed/alias atomic failure;
9. cell/declaration permutation rules and common-basis covariance;
10. downstream rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish composition of declared finite-cell Taylor enclosures. It will
not establish an optimal partition, general convergence, event timing, derivative
truth, WCET, hardware safety, deployment, or authority.
