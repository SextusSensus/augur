# Round 596 compliant stick–slip contact ABI: sealed progress

Status: sealed on 2026-08-17  
ABI: v241  
Package version: 2.0.0

ABI v241 adds a revisioned local contact-state transition instead of treating
friction as a memoryless force cap. It advances normal compression with a unilateral
Kelvin–Voigt law and advances the two-dimensional tangential spring state with a
Coulomb radial return. Its explicit modes are separated, sticking, and sliding.

For time step $h$, compression rate $v_n^+$, and tangential velocity $v_t^+$,

$$
\delta_n^+=\max(0,\delta_n+h v_n^+),\qquad
N=\max(0,k_n\delta_n^+ + c_n v_n^+),
$$

and the elastic trial state is $\xi^*=\xi+h v_t^+$. It sticks when
$k_t\|\xi^*\|\le\mu N$; otherwise it returns radially to
$\|k_t\xi^+\|=\mu N$. Separation resets tangential memory. The certificate exposes
elastic energy, normal damping loss, frictional slip loss, accounted work, and the
floating-point balance residual without claiming whole-system passivity.

The reference fixtures produce normal force `10 N`, a sticking tangential force of
`1 N`, a sliding force exactly at the `5 N` Coulomb limit, and `4.75 J` frictional
dissipation. Opening motion separates and clears tangential memory; damping produces
the declared `12 N` compression force. An emitted sliding state is accepted as the
identity-bound prior state for the next revision.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v241 layout and physics tests: 2/2 passed.
- ABI v227/v237/v238/v239/v240/v241 focused chain: 12/12 passed.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 240 installed public headers are byte-identical to source.
- ABI v241 header SHA-256:
  `7A1B784F8E03BA1713DA5D68F50D60975FB38FD38CC2AF9054D07FBD017A05E5`.

Zero/non-finite time step, invalid stiffness/damping/friction, non-finite velocity,
inconsistent prior mode/energy, stale revision, frame mismatch, state-identity
alteration, reserved fields, and output aliasing fail atomically. Replay is
byte-identical, a common tangent-basis rotation preserves scalar physics, and inputs
remain immutable.

Score change: robot physics 65% -> 68% (+0.36 weighted), persistent environment
state 61% -> 62% (+0.10), multi-object/contact dynamics 43% -> 45% (+0.20), and
verification 96% -> 97% (+0.07). Overall moves from 60.44% to **61.17%** (public
shorthand 61%). Actual training remains 2%; the formal 60% training milestone remains
uncertified despite the numerical score.

ABI v241 is a discrete local Kelvin–Voigt/Coulomb approximation driven by supplied
relative velocities. It does not infer contact geometry, solve coupled multi-contact
dynamics, prove exact continuum behavior, certify a whole grasp or trajectory,
perform perception, or authorize control, safety, hardware, deployment, or execution.
