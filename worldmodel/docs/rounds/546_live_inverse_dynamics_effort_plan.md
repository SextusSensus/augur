# Round 546 live inverse-dynamics effort: sealed plan

Status: sealed  
ABI: v209

## Objective

Evaluate the complete ABI v208 fixed-base rigid-tree problem and publish the required
generalized torque or force for every active joint, plus transmitted body wrenches,
under exact assembly lineage.

## Separation from the provider-effort path

ABI v205 records effort proposed by a provider. ABI v209 records effort required by
the declared rigid-body dynamics problem. They answer different causal questions and
must not share an identity or silently substitute for one another. A later contract
may compare ABI v209 demands with actuator envelopes.

For generalized coordinates `q`, velocities `qdot`, accelerations `qddot`, declared
tree model `M`, gravity/base acceleration, and body external wrenches, ABI v9 recursive
Newton-Euler evaluation computes

`tau = ID_M(q, qdot, qddot, gravity, base_acceleration, external_wrenches)`.

Revolute components are dimensioned as torque in newton-metres; prismatic components
are force in newtons. Fixed joints publish no generalized effort dimension but retain
their transmitted spatial wrench. The result is a deterministic demanded effort for
one declared state/model—not an uncertainty enclosure.

## Required gates

1. Export a fixed-capacity C17 ABI v209.
2. Consume the exact content identity of one accepted ABI v208 assembly certificate.
3. Revalidate all embedded config, tree, state, wrench, completeness, lineage, and
   no-authority fields before evaluation.
4. Invoke the sealed ABI v9 recursive Newton-Euler kernel atomically and publish one
   body result in deterministic tree order.
5. Publish torque/newton-metre for every revolute joint and force/newton for every
   prismatic joint; fixed joints retain transmitted wrench with no effort dimension.
6. Preserve body/joint identities, joint velocity, required effort, transmitted body
   wrench, and stable limiting body/joint witnesses.
7. Cross-check single revolute gravity and prismatic acceleration/gravity/external-
   force cases against independent closed forms.
8. Exercise fixed, serial, branched, mixed joints, zero motion, velocity coupling,
   gravity scaling, acceleration and external-wrench linearity, sibling permutation,
   exact ties, malformed/trailing assembly, lineage substitution, aliasing, and byte
   determinism.
9. Require finite outputs and fail without modifying caller output on every error.
10. Mark declared-model inverse dynamics and effort computation true, while keeping
    model truth, parameter identification, actuator feasibility, calibration,
    continuous feedback, collision, controller, hardware, safety, deployment,
    runtime, and execution authority false.
11. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove the generalized effort required by the exact declared fixed-base
rigid-tree model, assembled state, gravity/base acceleration, and external wrenches.
It will not prove that the model parameters match reality, cover state/model
uncertainty, include floating-base or contact constraints, fit an actuator envelope,
track under feedback, avoid collision, or authorize hardware execution.
