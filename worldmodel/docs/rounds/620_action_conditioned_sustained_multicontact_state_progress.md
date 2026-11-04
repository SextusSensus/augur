# Round 620 action-conditioned sustained multicontact state: sealed progress

Status: sealed on 2026-08-17  
ABI: v267  
Package version: 2.26.0

ABI v267 extends the instantaneous ABI v266 impact into a bounded sustained-contact
state transition. It binds gravity and per-body external wrench, kinematic supports,
spatial contact-point Jacobians, world-frame inverse inertia, persistent contact
memory, coupled normal/friction impulses, support reactions, stick/slip/separation,
body pose/twist updates, uncertainty, provenance, and fail-closed authority.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 375/375
  in 813.49 seconds.
- The focused rotational-impact, simultaneous-impact, and sustained-contact chain
  passes 9/9.
- A zero-duration step reproduces every applicable ABI v266 body transition byte for
  byte.
- A static two-contact, three-body stack carries exactly 19.62 N at the lower support
  and 9.81 N at the upper support; maximum penetration is approximately
  4.57e-13 m and the external-support momentum receipt closes.
- Removing the lower support produces the expected causal falling state instead of
  retaining a fabricated support impulse.
- Sub-threshold lateral action sticks, super-threshold action slides at its Coulomb
  bound and produces the expected rotational response, and action reversal preserves
  the declared symmetry.
- Contact memory records immutable parent/child identities, mode, activity, impulse,
  anchor, age, and transition time across creation, persistence, and separation.
- Replay and body/contact permutations are byte invariant. Common time translation,
  proper rigid-frame rotation, quaternion sign, uncertainty monotonicity, and
  1 x 0.01 s versus 10 x 0.001 s step refinement preserve applicable results.
- Malformed controls/memory, broken state binding, non-SPD inertia, invalid incidence,
  uncertainty overflow, solver nonresolution, tampering, and aliases fail atomically
  or produce explicit unresolved abstention without execution authority.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 266 installed public headers match source; nine source headers remain internal.
- ABI v267 header SHA-256:
  `68FE99126A2575FA98324785BD3D3E60B1002F55104D8886063ABEF6E17BE411`.
- Metadata reports package 2.26.0 and sustained multicontact ABI v267.

Score change: scientific direction 94% -> 95% (+0.05), robot physics 90% -> 93%
(+0.36), persistent environment state 96% -> 97% (+0.10), multi-object/contact
dynamics 96% -> 98% (+0.20), and product onboarding 96% -> 97% (+0.02). Overall
moves from 83.90% to **84.63%** (public shorthand 85%). Actual training remains 2%;
production, safety, hardware, and deployment milestones remain uncertified.

This establishes bounded rigid-body sustained contact—not compliant deformation,
articulated-body joint constraints, learned material parameters, calibrated
probability, arbitrary long-horizon stability, safety certification, real-time
control, hardware validation, controller authority, or execution.
