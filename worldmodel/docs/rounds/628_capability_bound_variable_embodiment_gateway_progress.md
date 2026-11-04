# Round 628 capability-bound variable embodiment gateway: sealed progress

Status: sealed on 2026-08-17

Official research-to-product completion is **90.97%** (public shorthand 91%);
actual training remains independently measured at **2%**.

This round is explicitly virtual-only. It grants no ROS 2, fieldbus, HIL,
real-hardware, hard-real-time, safety-certification, or physical-execution authority.

## What is now proven

- A frozen, exact-schema source manifest compiles two variable embodiments: a
  seven-channel six-axis arm/gripper and a six-channel mobile manipulator.
- Four materially different vendor layouts compile into one canonical contract with
  eight typed capabilities across joint position, velocity, effort, wheel velocity,
  and gripper position. Compilation is deterministic with manifest identity
  `576bb8d1cfb8e164c8a230abd4e943bad3f577113ea0fe9c81b1a5461c287913`.
- Immutable negotiation selects the exact adapter/device/gateway capability
  intersection, binds identity and lifecycle expiry, and refuses 20 atomic faults.
- Independent virtual devices produce 120 canonical states and 120 unique receipts.
  All 16 family/vendor command paths round-trip. Maximum state parity error is
  `4.163336342344337e-17`; maximum action error is
  `1.734723475976807e-18`.
- The independent variable-dimension gateway completes 16 active typed lifecycles,
  including acknowledgement and outcome verification. Four shadow lifecycles emit
  semantic hold and zero vendor commands; two watchdog classes latch hazards.
- The adversarial matrix passes 67 atomic state, proposal, acknowledgement, outcome,
  and untrusted-process faults. Every refusal produces empty dispatch, semantic hold,
  no cycle advancement, and false physical authority.
- Six transformation proofs pass: vendor enumeration, canonical channel order, axis
  sign, unit scale, clock origin, and capability order. Maximum transformed state and
  action errors are `1.249000902703301e-16` and
  `2.220446049250313e-16`. Cartesian frame rotation is correctly not claimed because
  this contract exposes joint/gripper scalars rather than Cartesian vectors.
- Three exact schemas validate the source, compiled manifest, and 148 real lifecycle
  frames. The strict warning-as-error build and fresh install pass.
- Six source evidence artifacts are byte-identical to executions from the installed
  package. The Round 624 predecessor audit passes 8/8 gate groups, and the complete
  registered regression passes **392/392** in **854.76 seconds**.

## Evidence identities

- Compiler file SHA-256: `20a3d373efc90a0fd0f6b7e7bb00fa2dcc7ba305e5b2bb46b6c618e2fa5b72a8`
- Negotiation file SHA-256: `3bbc2eab01d6616f6fcb9b44a83e74d4880f1520fbc79efb1d86e4fdbab16782`
- Adapter file SHA-256: `607b45b42f550be91f757ee9a123e43942256e0ecefdf6c69255e45376023c54`
- Gateway file SHA-256: `3683e14edfa4e9dbf1a6398d84245afe835853a4c49b2f14c1e9215986a4b365`
- Adversarial file SHA-256: `9a6ebb26a090b6466ba9279e9d319381f8f5cdfe9285170e4cc1bab75dae7439`
- Transformation file SHA-256: `80d07fa4d7822004d853f01c35c455d3a3b50f38c042cdbbd09a0d40064a0df2`

## Score movement

- Embodiment adapters: 88% -> 94% (+0.30 weighted point).
- Simulator/hardware integration: 68% -> 72% (+0.20 weighted point).
- Independent safety supervisor: 62% -> 67% (+0.25 weighted point).
- Overall: **90.22% -> 90.97%** (+0.75 point).

The score increase reflects reusable typed embodiment portability and independent
virtual lifecycle enforcement. It does not reduce the remaining training, physical
sensor, hardware, real-time, or certified-safety evidence requirements.
