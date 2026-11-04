# Round 239: Friction-Perturbation Reachability

Result: **PASS**, 10/10 gates.

This round extends certified coupled-contact reachability from fixed friction to
simultaneous continuous demand and friction uncertainty. For a selected mode,

`M(mu)=M0+DeltaM`, `B=M0^-1`, `E=B DeltaM`.

The structured slip-row perturbations give a computable bound `rho` on
`||E||_infinity`. When `rho<1`, the Neumann series proves every mode matrix in the
friction box is invertible and bounds inverse amplification by `1/(1-rho)`. Demand
and friction forcing terms then yield a conservative infinity-norm impulse radius.
The certificate is exposed only if the resulting impulse/contact-velocity hulls
also preserve every defining mode inequality over the whole box.

All 120 generated boxes through three contacts certify, including 68 containing
one or more slip modes. All 23,360 explicit joint demand/friction corners and
20,040 independent interiors remain inside the predicted impulse hull and retain
the selected mode. Point-box error is `2.61e-16`; every exact fixed-friction affine
hull from Round 238 lies inside the new conservative hull. Widening uncertainty
never claims a smaller radius.

Maximum certified contraction factor is `2.601e-4`, maximum impulse perturbation
radius `3.616e-4 N s`, and minimum physical mode margin `4.535e-4`. Reflection and
permutation errors are zero. A deliberately broad friction interval fails the
contraction test; a boundary-crossing box returns no hull. Replay and malformed-
input gates pass, and all outputs remain nongranting.

Unlike Round 238, these component hulls are conservative norm enclosures rather
than exact extrema. The result fixes `A` and a single mode. It does not certify
operator uncertainty, mode-crossing boxes, persistent dynamics, feedback,
real-time operation, hardware safety, or execution authority.
