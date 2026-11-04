# Round 349 preregistration: closed-loop contact-load propagation

Round 348 certifies one compliant step and fail-closed conversions, but it does not
yet prove that finite contact forces are propagated consistently through a multi-step
whole-body trajectory. Add a fixed-capacity composition that advances v18 contact
state, promotes support only through v16 dwell logic, maps accepted contact forces to
world/body external wrenches, and invokes v15/v9 whole-body feasibility with one
atomic state transaction.

The composition must preserve identities, frames, units, timestamps, topology, and
energy/momentum witnesses across every boundary. No support force may be assumed:
all external contact wrenches must be derived from the converged v18 result of the
same candidate and timestep. A failure in contact solve, persistence, wrench mapping,
inverse dynamics, contact feasibility, actuation, electrical, thermal, or source
feasibility must abstain and leave all persistent states unchanged.

Pre-seal lifecycle review refines “persistence failure”: a determinate v16 transition
that has not yet satisfied minimum dwell is not a solver failure. Rolling it back
would prevent dwell from ever accumulating. ABI v19 must therefore distinguish
candidate-local contact-state advancement from downstream physical-state commit.
A valid pre-stable approach/sustain/separation step may advance only v18/v16 state;
structural, indeterminate, solver, wrench, or downstream physical failures advance
nothing. Full feasibility advances both contact and downstream states. The two commit
classes must be reported separately.

Pre-implementation interface audit found that ABI v15 currently solves support
wrenches rather than accepting prescribed finite wrenches. Feeding a v18-derived
wrench to v9 while allowing v15 to solve another support wrench would double-count
contact and break provenance. Round 349 must therefore add a prescribed-wrench
physical path that validates the exact v18-derived wrench against support cones and
uses that same wrench in inverse dynamics; it may not compare against or substitute
an independently optimized support force.

ABI v9 external-wrench records do not identify load provenance. To prevent accidental
replacement or double counting, the first v19 composition must reject nonempty
predeclared external-wrench lists. Its v9 list is generated exclusively from the
current v18 contact results. Supporting mixed aerodynamic, payload, and contact loads
requires a later typed-provenance extension rather than an ordering convention.

Post-build semantic audit of the first v19 composition found one remaining ordering
constraint: prescribed contact balance must be checked after inverse dynamics has
computed the articulated root reaction. Validating against the caller's pre-update
floating request would omit that reaction; relying only on v15's zero-contact solve
would prove net cancellation but not the exact prescribed-wrench cone/balance path.
Acceptance therefore requires a v15 prescribed-wrench entry point (or equivalent
shared staged primitive) that uses the computed root reaction and never invokes the
support optimizer.

The sealed harness must test:

1. analytic one-body and two-body force-to-generalized-load mappings;
2. multi-step approach, impact initialization, compliant loading, sustained support,
   unloading, separation, and re-contact timelines;
3. v16 dwell/hysteresis promotion and demotion without premature stable support;
4. equality between derived contact wrenches and v9 external-wrench load effects;
5. atomic v18/v16/v15 state commit and rollback under every downstream failure;
6. contact/body permutation and global rigid-frame covariance end to end;
7. timestep subdivision, energy/work consistency, momentum balance, and long-horizon
   bounded-state behavior;
8. invalid identity/frame/unit/time/topology/capacity/nonfinite/alias failures without
   partial output;
9. fixed-capacity, allocation-free ABI v19 with ABIs v1-v18 SDK/package integrity,
   warning-clean builds, deterministic replay, and timing distributions; and
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish atomic declared-model load propagation across the existing
native certificates. It cannot establish sensor/material truth, feedback-controller
stability, actuator tracking, WCET, hardware safety, deployment, or authority.
