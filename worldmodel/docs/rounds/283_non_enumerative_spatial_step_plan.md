# Round 283 preregistration: non-enumerative spatial contact step

## Question

Can the Round 282 operator safely advance spatial rigid bodies while preserving
the physical certificate boundary established by the bounded joint solver?

## Construction

Independently assemble the generalized free velocity, inverse mass matrix,
normal and tangent Jacobians, transported elastic history, and contact Delassus
blocks. Solve the coupled operator without active masks, reconstruct impulses
and endpoint velocity, and advance poses only after all certificates pass.

## Required certificates

- normal nonnegativity and complementarity;
- endpoint gap nonpenetration;
- tangent-plane and Coulomb-cone feasibility;
- generalized contact momentum balance;
- nonnegative constitutive dissipation;
- nonpositive kinetic-plus-stored energy change;
- backward-Euler energy identity;
- valid pose rotation and nongranting authority.

## Evidence

On overlapping one-to-five-contact systems, compare accepted states with the
promoted bounded solver. On larger systems beyond the active-mode budget, test
direct spatial advancement and explicit safe abstention. Exercise contact and
world-frame transformations.

## Falsifiers

Any returned state fails a listed certificate, disagrees materially with the
bounded reference where both certify, changes under physical relabeling, or is
returned after the operator fails. Passing remains bounded simulation evidence,
not hardware approval or universal large-contact convergence.
