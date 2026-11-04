# Round 224 Plan: PyBullet Impulse-Response Adapter

Use the locally installed PyBullet engine in headless `DIRECT` mode as a genuine
external velocity-transition backend. Instantiate planar point-mass bodies with
declared SI mass, zero gravity, zero damping, fixed timestep `dt=1/240 s`, and
native collision solving disabled during identification. Preserve the Round 223
scene's contact pairs and orthonormal frames as the observation contract.

For every normal/tangential basis impulse `I` in `N s`, apply center-of-mass world
force `F=I/dt` for exactly one engine step, observe body velocities in `m/s`, and
recover the contact-space response column. Reset the full engine state before
every probe. Add only the scene-declared compliance after measurement; infer free
demand from a zero-force step. The adapter must report engine version, connection
mode, timestep, units, reset count, step count, and force applications.

Compare PyBullet extraction against both Round 223 local backends across disjoint
chain, branching, and cyclic scenes. Require operator/demand/friction and cone-
solver impulse agreement; timestep invariance at `1/120`, `1/240`, and `1/480 s`;
rotation and relabeling invariance; deterministic replay; exact call accounting;
detection of force-sign, timestep, damping, reset, and compliance corruption;
engine disconnect cleanup; no-state mismatch refusal; and nongranting outputs.

This tests external-engine free velocity/impulse semantics and adapter mechanics.
Native PyBullet collision/contact impulses are deliberately disabled, so the round
does not establish equivalence to PyBullet's contact solver, cross-engine transfer,
sensor grounding, deformable contact, real-time latency, hardware safety, or
deployment authority.
