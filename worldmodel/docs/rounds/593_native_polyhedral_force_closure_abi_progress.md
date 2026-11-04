# Round 593 native polyhedral force-closure ABI: sealed progress

Status: sealed on 2026-08-17  
ABI: v238  
Package version: 1.97.0

The Round 589 polyhedral Coulomb force-closure and capped external-wrench programs
now run inside the portable native SDK. ABI v238 constructs dimensionless spatial
wrenches, computes rank by pivoted elimination, and solves positive-span margin and
minimum maximum-cap utilization with bounded two-phase simplex. It directly emits a
content-bound ABI v237 force-aware proposal using distance and commanded force caps.

For the nominal tetrahedral grasp, native output is rank 6, positive-span margin
`0.03125`, and utilizations `0.20536142810444769` and `0.1685861864614136`. Relative
to Python/SciPy, absolute error is `3.469446951953614e-18` for the margin and
`1.6653345369377348e-16` for each utilization.

Rigid rotation, translation, uniform scale, contact permutation, and replay pass.
Frictionless, two-contact rank-deficient, insufficient-cap, high-torque, and
out-of-distance cases fail the appropriate closure, stability, or proposal gate.
Malformed frames, excessive evidence caps, odd cone size, invalid tolerance,
nonfinite geometry, reserved fields, and output aliasing fail atomically.
Infeasible LPs use an explicit `feasible=false` flag while all numeric output fields
remain finite.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v238 C layout and C++ integration: 2/2 passed.
- ABI v227, v237, and v238 focused predecessor/current suite: 6/6 passed.
- Python/native scientific parity harness passes.
- Isolated installed-package C17 consumer builds and runs.
- All 237 installed public headers are byte-identical to source.
- ABI v238 header SHA-256:
  `BFF154F7EAAB9C6E68D104E26DACE8915AC59DCA134D8C4A08130082907FF209`.

Score change: verification 93% -> 94% (+0.07 weighted) and product onboarding
77% -> 80% (+0.06). Overall moves from 59.59% to **59.72%** (public shorthand 60%).
Robot-physics and contact scores do not increase because Round 589 already counted
the same mathematics; this round ports and independently verifies it. Training
remains 2%, so the formal 60% trainable-open-system milestone remains uncertified.

The ABI is bounded to 2–8 contacts, 4–16 even cone sides, and eight external wrench
scenarios. It certifies the finite inscribed cone, not the exact circular cone, and
does not authenticate sensors, commit attachment, control hardware, or authorize
safety, deployment, or execution.
