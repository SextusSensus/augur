# Round 550 live inverse-dynamics state interval assembly: preregistered plan

Status: preregistered  
ABI: v213

## Objective

Publish complete position, velocity, and acceleration intervals in each active joint's
dynamics coordinate system while preserving the exact nominal ABI v208 state. This
closes the state-uncertainty input gap before interval recursive Newton-Euler dynamics
is extended beyond parameter and load uncertainty.

## Mathematical contract

For canonical snapshot intervals `[p-,p+]`, `[v-,v+]`, signed dynamics transform
`q = d x + o`, target transform `x_t = a x`, and ABI v207 affine law

`u_t = kp p_t + kv v_t + b`,

the dynamics-coordinate intervals are the exact affine images

`Q = d [p-,p+] + o`,

`V = d [v-,v+]`,

`A = (d/a) (kp a[p-,p+] + kv a[v-,v+] + b)`.

Every multiplication by a signed scalar must reorder endpoints. The published nominal
values must be byte-identical to ABI v208 and contained in their intervals.

## Required gates

1. Export a fixed-capacity C17 ABI v213.
2. Consume exact content identities for ABI v208 assembly, ABI v207 witnesses, ABI
   v202 semantic binding, ABI v196 ingress, and ABI v208 model manifest.
3. Independently rerun ABI v208 assembly from the supplied children and require a
   byte-identical nominal certificate.
4. Join every active rigid-body joint, model binding, affine witness, semantic
   relation, position channel, velocity channel, and nominal state exactly once.
5. Apply both signed transforms with exact affine endpoint selection; never reuse an
   effort transform or assume missing state is zero.
6. Publish position, velocity, and acceleration intervals, widths, nominal values,
   stable widest witnesses, units, body/joint/entity/channel identities, and lineage.
7. Cover revolute, prismatic, mixed, negative transforms, offsets, position-target and
   velocity-target laws, fixed bodies, arbitrary model/snapshot order, zero-width
   intervals, exact ties, and boundary containment.
8. Compare at least 1,000 generated affine boxes against exhaustive corner oracles.
9. Reject missing, duplicate, wrong-unit, mismatched, nonfinite, trailing, substituted,
   overflowing, aliased, and malformed evidence with atomic output failure.
10. Keep inverse-dynamics interval evaluation, parameter truth, calibration, actuator
    feasibility, feedback, collision, hardware, safety, deployment, runtime, and
    execution authority false.
11. Pass full Windows/Linux, installed-consumer, metadata, and header-parity gates.

## Claim boundary

Passing will prove exact affine coordinate enclosures for the declared current joint
state and ABI v207 acceleration law. It will not yet prove a multibody effort enclosure
under those state intervals; that requires interval trigonometric transforms and
state-dependent recursive Newton-Euler propagation in a later contract.
