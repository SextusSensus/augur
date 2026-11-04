# Round 362 preregistration: cross-cell Taylor consistency transitions

## Motivation

ABI v31 accepts independently declared local Taylor cells. It verifies partition
geometry but does not prove that adjacent cells describe one physically consistent
residual trajectory. Round 362 will add bounded transition constraints connecting the
terminal enclosure of cell $m$ to the capture enclosure of cell $m+1$.

## Proposed constraints

For cell width $w_m$, propagate residual rate and its derivative:

$$
Q_{m+1}\supseteq Q_m+J_mw_m+\tfrac12K_mw_m^2,
\qquad
J_{m+1}\supseteq J_m+K_mw_m.
$$

The adapter will require the next declared capture enclosure to contain the complete
propagated enclosure. Mere nonempty intersection is insufficient: it proves only that
one value is compatible and can discard other admissible predecessor states. The
adapter will not silently replace either declaration with a midpoint or assume
equality. Full interval containment is conservative but still does not preserve
cross-cell correlation or prove one global trajectory exists.

## Preregistered gates

1. exact one-cell ABI-v31 reduction;
2. exact quadratic multi-cell transition consistency;
3. interval transition enclosure under signed curvature;
4. widening monotonicity and valid refinement diagnostic;
5. inconsistent $Q$ and inconsistent $J$ negative controls;
6. hybrid ambiguity atomic abstention;
7. transition/cell identity, epoch, frame, units, provenance, validity binding;
8. partition/malformed/capacity/alias atomic failure;
9. identity-group permutation and common-basis covariance;
10. downstream rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish pairwise interval consistency of declared cells, not existence
or uniqueness of one global smooth trajectory, optimal refinement, convergence, event
timing, derivative truth, WCET, hardware safety, deployment, or authority.
