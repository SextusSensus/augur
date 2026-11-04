# Round 596 plan: compliant stick–slip contact transition ABI

Status: preregistered before implementation

## Objective

Add a portable, stateful one-contact transition that evolves normal compliance and
tangential stick–slip memory over one declared time step. This fills a physical gap
left explicit by ABI v240: an instantaneous wrench certificate cannot determine
whether a contact remains stuck, starts sliding, separates, or dissipates energy.

The first implementation is deliberately a local contact law. A later round may
compose several such transitions with dynamic grasp loading; this round must not
claim whole-grasp or trajectory authority by itself.

## State, parameters, and update

The contact frame is right-handed and identity-bound. State contains nonnegative
normal compression $\delta_n$, normal compression rate $v_n$, two-dimensional
tangential spring displacement $\xi_t$, and a monotonically increasing revision.
Inputs contain next-step relative contact velocities $v_n^+$ and $v_t^+$, time step
$h>0$, stiffnesses $k_n,k_t>0$, damping $c_n\ge0$, and friction $\mu\ge0$.

The preregistered semi-implicit normal update is

$$
\delta_n^+=\max(0,\delta_n+h v_n^+),\qquad
N^*=k_n\delta_n^+ + c_n v_n^+,
\qquad N=\max(0,N^*).
$$

If $\delta_n^+=0$ or $N=0$, the contact separates, force is zero, and tangential
memory resets. Otherwise the elastic tangential trial state and force are

$$
\xi_{\mathrm{trial}}=\xi_t+h v_t^+,
\qquad t_{\mathrm{trial}}=-k_t\xi_{\mathrm{trial}}.
$$

If $\|t_{\mathrm{trial}}\|\le\mu N$, the contact sticks and retains
$\xi_t^+=\xi_{\mathrm{trial}}$. Otherwise it slides using the radial return

$$
t^+=-\mu N\frac{\xi_{\mathrm{trial}}}{\|\xi_{\mathrm{trial}}\|},
\qquad \xi_t^+=-t^+/k_t.
$$

The sign convention, stored energy, damping work, friction work, and a bounded
floating-point dissipation audit must be exposed so that energy creation is tested,
not assumed. Any inconsistent zero-direction slip case must fail closed.

## Acceptance gates

1. C17 layout consumer reports ABI v241 with dimensioned SI fields and frame identity.
2. Zero tangential motion preserves a compressed sticking contact.
3. Sub-cone tangential motion sticks and updates elastic memory exactly.
4. Super-cone tangential motion performs a radial return to $\|t\|=\mu N$.
5. Opening motion separates, clears force, and resets tangential memory.
6. Normal damping has the declared compression-rate sign and never creates tensile
   contact force.
7. Stored-energy and dissipative-work accounting rejects positive unexplained energy
   beyond a scale-aware numerical tolerance.
8. Common rotation of the tangent basis preserves normal force, tangential-force
   norm, mode, energy, and dissipation.
9. Non-finite values, nonpositive step/stiffness, negative damping/friction, invalid
   prior state, stale revision, frame/identity mismatch, reserved fields, and aliasing
   fail atomically.
10. Strict MSVC tests, deterministic replay, input immutability, installed C consumer,
    predecessor compatibility, and public-header parity pass.
11. The certificate is a discrete local Kelvin–Voigt/Coulomb approximation. It does
    not establish exact continuum contact, contact geometry, whole-grasp stability,
    collision freedom, controller stability, safety, hardware, or execution authority.
