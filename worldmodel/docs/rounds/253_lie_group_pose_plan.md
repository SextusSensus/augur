# Round 253 Plan: Lie-Group Spatial Pose Integration

Round 252 advances Euclidean generalized coordinates, but a rigid body's
orientation belongs to `SO(3)`. This round preregisters a pose state
`(p,R) in R^3 x SO(3)` with world-frame linear velocity `v` and body-frame
angular velocity `omega`.

For positive `dt`, use

`p_(k+1)=p_k+dt v`,

`R_(k+1)=R_k Exp(dt [omega]_x)`.

Evaluate Rodrigues coefficients with small-angle series to avoid division loss.
Validate every input rotation by finite entries, `R^T R=I`, and `det(R)=+1`.
The output must expose orthogonality and determinant residuals, advance monotone
step/time, preserve inputs, and grant no authority.

Preregister exact zero twist, analytic translation, principal-axis rotation,
same-twist semigroup composition, independent unit-quaternion oracle agreement,
near-zero and near-pi robustness, 10,000-step manifold preservation, world-frame
equivariance, body-frame basis equivariance, deterministic replay/nonmutation,
invalid/reflection refusal, and nongranting output. This is pose kinematics after
velocity is known. It does not integrate coupled spatial inertia/wrenches,
discover collision events, choose actions, or authorize hardware.
