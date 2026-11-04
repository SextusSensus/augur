# Round 269 Plan: Certificate-Defined Cone Termination

Round 268 remains negative because three numerically excellent candidates carry
an unsuccessful SLSQP metadata flag. For a convex program, that flag is neither
necessary nor sufficient for global optimality. Round 269 preregisters an opt-in
termination rule while leaving Round 268's default path and evidence unchanged.

A candidate may be returned when, and only when, all of the following hold under
the fixed `2e-6` certificate tolerance:

- product-cone and coupled normal primal feasibility;
- nonnegative reconstructed active multipliers;
- KKT stationarity and complementarity;
- tangent/Coulomb/nonpenetration physical reconstruction;
- direct versus analytic energy identity and nonpositive tangent energy.

The underlying optimizer success flag remains recorded. If it is false but the
complete certificate passes, status explicitly reports certificate-defined
acceptance. Any failed mathematical or physical certificate still returns no
impulse and no post-state.

Preregister the identical Round 268 seed and 500-graph generation, all 500
certified, exact preservation of the 497 former successes, recovery of exactly
the three historical abstentions, unchanged KKT/physics/objective/oracle gates,
explicit failed-certificate abstention under a deliberately impossible tolerance,
replay, mode accounting, equivariance, and nongranting authority.

Joint normal/tangent optimization, persistence, large-graph friction, collision
discovery, hardware safety, and execution authority remain outside scope.
