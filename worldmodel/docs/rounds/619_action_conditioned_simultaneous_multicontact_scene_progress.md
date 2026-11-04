# Round 619 action-conditioned simultaneous multicontact scene: sealed progress

Status: sealed on 2026-08-17  
ABI: v266  
Package version: 2.25.0

ABI v266 generalizes the sealed rigid-body pair transition into one bounded scene
containing up to four bodies and four simultaneous contacts. It canonicalizes body
and contact identities, constructs one coupled scene solve, applies robot action
velocities before impact, and emits per-body transitions, per-contact receipts,
conservation evidence, uncertainty, causal identities, and fail-closed authority.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 372/372
  in 824.58 seconds.
- The focused ABI v265/v266 and coupled-impact chain passes 7/7.
- A one-contact scene reproduces ABI v265 byte-for-byte for both body transition
  records and exactly reproduces its energy receipts.
- A symmetric three-body/two-contact zero-restitution impact resolves all three
  bodies to 1/3 m/s in one coupled solve. The preregistered sequential construction
  instead yields 1/2, 1/4, and 1/4 m/s, with aggregate velocity delta 1/3 m/s.
- Permuting input body order and contact order produces byte-identical canonical
  body and contact outputs.
- An off-center multicontact challenge produces nonzero spin while conserving total
  angular momentum about the common world origin.
- Tangential challenges obey every declared Coulomb cone, accepted contacts are
  non-penetrating, and total translational-plus-rotational energy does not increase.
- Byte replay, common time translation, proper rigid-frame rotation, quaternion-sign
  equivalence, input-order invariance, and uncertainty monotonicity pass.
- Excess aggregate uncertainty produces explicit unresolved abstention and never
  authorizes execution.
- Invalid incidence, non-SPD inertia, malformed values, identity tampering, and
  output aliasing fail atomically.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 265 installed public headers match source; nine source headers remain internal.
- ABI v266 header SHA-256:
  `CF9F93268A9AAE33BDFF3BDA6B274342BAF99E76BAB75CF8B4C1542180EA73CA`.
- Metadata reports package 2.25.0 and simultaneous multicontact ABI v266.

Score change: scientific direction 93% -> 94% (+0.05), robot physics 87% -> 90%
(+0.36), multi-object/contact dynamics 92% -> 96% (+0.40), and product onboarding
95% -> 96% (+0.02). Overall moves from 83.07% to **83.90%** (public shorthand 84%).
Actual training remains 2%; production, safety, hardware, and deployment milestones
remain uncertified.

This establishes one bounded simultaneous rigid-body impact—not sustained contact,
resting stacks, force/torque control, articulated/deformable dynamics, learned
parameters, calibrated probability, long-horizon stability, safety certification,
real-time control, hardware validation, controller authority, or execution.
