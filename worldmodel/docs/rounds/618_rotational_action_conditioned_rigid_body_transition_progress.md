# Round 618 rotational action-conditioned rigid-body transition: sealed progress

Status: sealed on 2026-08-17  
ABI: v265  
Package version: 2.24.0

ABI v265 turns the repository's earlier coupled-impact mechanics into a sealed modern
world-model transition. It binds two rigid-body parent states and one robot action,
reconstructs the ABI v17 impulse solve, updates linear and angular velocities,
advances position and quaternion orientation, and records causal identities,
uncertainty, momentum, angular momentum, energy, and authority boundaries.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 369/369
  in 808.74 seconds.
- The focused coupled-impact/action-conditioned predecessor chain passes 10/10.
- A central zero-restitution impact with 2 kg and 1 kg bodies exactly reproduces the
  ABI v261 translational result: 2/3 N s impulse, both final x velocities 2/3 m/s,
  zero spin, conserved linear/angular momentum, and nonincreasing energy.
- Moving the contact point 0.5 m off-axis produces robot/object z angular velocities
  of +0.454545455 and -0.454545455 rad/s. Each angular impulse equals both
  `r cross J` and `I delta-omega`; total angular momentum about the common world
  origin is conserved.
- Terminal quaternions are normalized and advance with post-impact body angular
  velocity. Quaternion `q` and `-q` produce the same canonical terminal orientation.
- A tangential challenge remains inside the declared Coulomb cone and obeys the
  total translational-plus-rotational energy bound.
- Byte replay, common time translation, and proper rigid-frame rotation preserve the
  applicable physical results.
- Increased position/orientation/contact-normal uncertainty converts resolution to
  explicit abstention and never authorizes execution.
- Non-SPD inertia, broken action identity, invalid frames/units/ranges, malformed
  values, tampering, and output aliases fail atomically.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 264 installed public headers match source; nine source headers remain internal.
- ABI v265 header SHA-256:
  `39D5186EDCF4850ED828A06DCB6FC27DDC389D2B8F8B16E82B352DC0456F00FB`.
- Metadata reports package 2.24.0 and rotational transition ABI v265.

Score change: scientific direction 92% -> 93% (+0.05), robot physics 83% -> 87%
(+0.48), multi-object/contact dynamics 90% -> 92% (+0.20), and product onboarding
94% -> 95% (+0.02). Overall moves from 82.32% to **83.07%** (public shorthand 83%).
Actual training remains 2%; production, safety, hardware, and deployment milestones
remain uncertified.

This establishes one analytical rigid-body pair impact with constant-body-angular-
velocity pose propagation—not simultaneous multicontact, torque-free asymmetric-body
Euler evolution, sustained contact, articulated/deformable dynamics, learned
parameters, calibrated probability, long-horizon stability, safety certification,
real-time control, hardware validation, controller authority, or execution.

