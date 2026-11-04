# Round 245: Spatial Coulomb-Disk Contact

Result: **FAIL**, 9/10 gates.

A normal-first single 3D point-contact law now solves tangential maximum
dissipation inside the circular disk `||lambda_t||2<=mu lambda_n` for symmetric SPD
operators with zero normal/tangent coupling. Stick uses the unconstrained
two-dimensional minimizer. Slip solves `(A_tt+alpha I)lambda_t=d_t` by bisection
until the disk radius is saturated.

Across 1,000 cases, 497 separations return exactly zero, 47 sticks have zero
tangential contact velocity, and 456 slips saturate the disk within `1.33e-15`.
Maximum objective is zero, tangent-plane rotation error `1.33e-15`, and scalar
one-tangent reduction error `2.22e-16`. Zero friction, replay, coupling refusal,
malformed refusal, and nongranting gates pass.

The KKT-residual gate fails at `21.55` because the harness aggregates separation
and zero-friction cases where the reported free tangential stationarity equation is
not applicable. The supported stick/slip mechanics pass, but the preregistered
aggregate measurement remains failed. General normal/tangent coupling, multiple
spatial contacts, rolling/torsional friction, persistence, hardware, and execution
authority remain unsupported.
