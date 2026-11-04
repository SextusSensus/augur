# Round 272 Plan: Spatial Elastoplastic Friction

Round 271 stores tangent history but intentionally produces no force. Round 272
preregisters a passive constitutive law for supplied persistent contact geometry
and normal loads. It remains distinct from impact impulse.

For each stable contact, parallel-transport prior elastic displacement `e_k` into
the current tangent plane and add the measured material tangent increment
`Delta s`. Given stiffness `k>0`, Coulomb coefficient `mu>=0`, and supplied normal
force `N>=0`, perform radial return

`q=e_k+Delta s`, `R=mu N/k`, `e_(k+1)=Proj_{||e||<=R}(q)`,

then return body traction `t=-k e_(k+1)`. The plastic increment is
`q-e_(k+1)` and accumulates separately from reversible elastic displacement.
Zero normal load separates and clears elastic memory without inventing plastic
motion; zero friction is an active zero-radius yield state.

The discrete stored energy is `U=0.5 k ||e||^2`. Define absorbed work
`W=-t dot Delta s`. Radial projection gives

`W-(U_(k+1)-U_k)=k[0.5||e_(k+1)-e_k||^2
 + e_(k+1) dot (q-e_(k+1))]>=0`.

Preregister exact Hookean stick, exact Coulomb saturation, zero-load release,
zero-friction yield, monotone partition state consistency, reversal/plastic
accumulation, 100-step rotating-normal transport, per-contact and total discrete
energy balance, Newton-third-law linear/torque cancellation, contact/body/world
equivariance, 500 random multi-contact constitutive populations with observed
stick/slip/separation, deterministic replay, malformed/antipodal refusal, and
nongranting force-only output with no impulse, command, or execution authority.

This round does not solve normal force, integrate body velocity/pose, model
damping or rate dependence, discover contact identity, validate material
parameters from data, authorize hardware, or execute control.
