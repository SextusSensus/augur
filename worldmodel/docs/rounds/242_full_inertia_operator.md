# Round 242: Full Articulated-Inertia Operator

Result: **PASS**, 10/10 gates.

The diagonal inertia restriction is removed. For a symmetric interval family
`H=H0+DeltaH`, the implementation first proves every member SPD. With
`B=H0^-1`, `Q=|B|R_H`, and `||Q||_infinity<1`, the entrywise Neumann majorant

`|H^-1-B| <= (I-Q)^-1 Q |B|`

encloses the complete inverse family. A conservatively symmetrized inverse interval
then propagates through `A=J H^-1 J^T+C I`, after which Round 240 certifies
operator/demand/friction contact reachability.

All 90 full-inertia boxes through three contacts certify, including 50 slip-mode
boxes. Every one of 20,480 exhaustive one-contact combinations and 20,070 sampled
multi-contact mechanisms has its true inverse, effective operator, and impulse
contained in the corresponding nested intervals. Every sampled inertia/operator is
SPD and every selected contact mode remains consistent.

Point inverse error is exactly zero; point operator error is `3.55e-15`. Maximum
inertia inverse-contraction factor is `2.441e-6` and minimum inertia SPD margin
`2.00014`. Diagonal specializations contain Round 241's operator bounds. Reflection
error is zero, contact permutation error `8.88e-16`, and generalized-coordinate
permutation error `1.78e-15`. Widening is monotonic; SPD, inverse-contraction, and
malformed cases fail closed. Provenance/replay are deterministic and nongranting.

This certifies elementwise interval boxes for full SPD articulated inertia, but
discards correlations among physical parameters. Jacobians remain supplied
intervals rather than being derived from uncertain pose and geometry. Mode
crossings, persistent feedback, real-time operation, hardware safety, and execution
authority remain outside the evidence boundary.
