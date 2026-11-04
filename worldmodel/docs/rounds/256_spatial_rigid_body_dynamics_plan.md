# Round 256 Plan: Spatial Rigid-Body Wrench Dynamics

Round 255 accepts spatial pose kinematics but velocities are external inputs. This
round preregisters a single free rigid-body state with world-frame linear velocity
`v`, body-frame angular velocity `omega`, positive mass `m`, and body inertia
`I=I^T>0`.

Let integrated world linear wrench be `p=dt f+P` and integrated body angular
wrench be `u=dt tau+L`. Translation uses midpoint mechanics:

`m(v_1-v_0)=p`, `x_1=x_0+dt(v_0+v_1)/2`.

Rotation solves the nonlinear implicit-midpoint Euler equation

`I(omega_1-omega_0)+dt omega_m x (I omega_m)=u`,

where `omega_m=(omega_0+omega_1)/2`, using deterministic Newton iteration. Pose
advances with `R_1=R_0 Exp(dt [omega_m]_x)` and the accepted expansion-backed
translation state.

The discrete kinetic identity is exact:

`T_1-T_0 = v_m^T p + omega_m^T u`,

because `omega_m` is orthogonal to `omega_m x I omega_m`. Iteration exhaustion
must expose no next state.

Preregister spherical-inertia analytic motion, constant-force midpoint trajectory,
pure wrench impulses, asymmetric torque-free rotational energy, random full-SPD
momentum equations and work identity, Newton residual/work accounting, world-frame
and body-basis equivariance, deterministic replay/nonmutation, invalid physics and
budget refusal, expansion-pose provenance, and nongranting authority. This is one
free body; articulated/multi-body constraints, collision generation, action
selection, and hardware authority remain outside scope.
