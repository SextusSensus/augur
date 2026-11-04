# Round 597 plan: multi-contact grasp trajectory analysis

Status: preregistered before implementation

## Objective

Compose the instantaneous rigid-body demand of ABI v240 with the revisioned local
contact evolution of ABI v241 over a finite declared horizon. The result must answer
a concrete analysis question: **does this supplied grasp trajectory remain supported
by its evolving contacts at every evaluated step, and if not, where and why does it
first fail?**

This is the next bridge from isolated physics to possible decisions. Round 597 emits
an evidence-bound trajectory analysis for one candidate. Candidate generation,
multi-candidate utility/risk comparison, action selection, control, and execution
remain later boundaries.

## Bounded state and composition

The portable ABI uses fixed declared limits of at most four contacts and eight time
steps. Each contact has geometry aligned to one ABI v238 force-closure contact, a
starting ABI v241 state, stiffness/damping/friction parameters, and a sequence of
relative normal/tangential velocities. Each step has gravity, center-of-mass linear
acceleration, angular velocity, angular acceleration, and other applied-wrench
scenarios in one world frame.

At step $j$, each contact evolves first:

$$
z_{i,j+1}=\mathcal C_{241}(z_{i,j},v_{i,j+1},h_j).
$$

Its computed normal force becomes the physically available normal-force cap for the
corresponding polyhedral contact at that step. Contact friction and frame/geometry
lineage must match. The dynamic grasp query then evaluates

$$
D_j=\mathcal G_{240}
\left(a_j,\omega_j,\alpha_j,g_j,
\{N_{i,j+1},\mu_i,p_i,n_i,t_i\}_{i=1}^{C}\right).
$$

The trajectory is certified viable only if every local transition is accepted, no
required contact separates, every required-stick contact remains sticking, and every
dynamic grasp certificate is stable. The first failing step/contact and a typed
reason must be retained; later steps must not erase an earlier failure.

## Acceptance gates

1. C17 layout consumer reports ABI v242 with bounded arrays and no caller-owned or
   opaque ABI allocation. The nested ABI v238 reference simplex currently uses
   bounded-size internal dynamic workspace; allocation-free realtime execution is a
   separate open product gate and must not be claimed by this round.
2. A stationary multi-contact grasp remains viable across all steps.
3. A moderate commanded acceleration remains viable with evolving contact states.
4. Contact opening reports the exact first separation step/contact and rejects the
   trajectory analysis without converting prediction into observation.
5. Tangential overload reports first slip when stick is required.
6. Reduced normal force propagates into the ABI v240 force cap and can cause dynamic
   wrench-resistance failure even when geometry is unchanged.
7. A later recovery cannot erase the recorded first failure.
8. Every step/contact revision, state identity, geometry mapping, frame, time step,
   dynamic request identity, and nested certificate identity is independently checked.
9. Common rigid rotation preserves per-step modes, utilizations, failure location,
   viability, energy, and dissipation.
10. Deterministic replay and input immutability pass; malformed counts, stale state,
    non-finite motion, mismatch, reserved fields, and aliasing fail atomically.
11. Strict MSVC tests, ABI v227–v242 predecessor chain, installed C17 consumer, and
    public-header parity pass.
12. Output flags must deny perception, observed-state mutation, collision freedom,
    controller stability, safety, hardware, deployment, runtime, and execution.

## Claim boundary

This is a bounded rollout under supplied geometry, relative contact velocities,
parameters, and object-motion demands. It is not a coupled implicit contact solve:
the supplied motion drives local contact transitions. It does not infer trajectories,
compare candidates, choose an action, authenticate sensors, or prove real-world
stability. Those distinctions must remain visible in the certificate and paper.
