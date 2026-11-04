# Round 625 persistent closed-loop virtual embodiment: sealed progress

Status: sealed on 2026-08-17  
Reasoning subject: ABI v269  
Safety boundary: sealed Round 624 gateway  
Virtual plant: stateful PyBullet DIRECT

## Verified slices

- The arbitrary-state ABI v269 runner accepts a measured floating-base/joint state
  and bounded effort without fixed scenario-name selection or execution authority.
- The original one-step selector baseline is preserved as a failed experiment: it
  completed 30 feedback cycles but ended with `0.03229375 m` goal error.
- Preregistered Amendment 1 changes only selection to an 18-cycle, width-64 native
  ABI beam search. It retains the original action set, cost weights, 30-cycle budget,
  plant, gateway, and terminal gates.
- The amended nominal episode consumes the measured PyBullet state on every next
  cycle, reaches `0.0004 m` final position error, and ends at effectively zero joint
  velocity. All 30 commands pass through the independent gateway.
- The first contact-enabled baseline is preserved with zero observed contacts.
  Amendment 2 moves only the plane to `x=0.03 m`, correcting the disclosed geometry
  error caused by floating-base recoil.
- The corrected contact episode reaches `0.00041 m` final error while recording a
  maximum `0.12 N s` contact impulse below the frozen `2 N s` ceiling.
- Native-versus-PyBullet residuals are finite and explicitly reported rather than
  overwritten or described as exact parity.
- Candidate-order reversal preserves all 30 selected efforts and the exact terminal
  state. Time-origin shift preserves the plan; joint-axis/action sign transformation
  is equivariant; proper base-velocity rotation preserves the scalar joint decision.
- Full-step, two-half-step, and four-quarter-step evidence reports first-order
  convergence: position differences `0.00015 m` and `0.000075 m`, ratio `0.5`.
- Stale-state and nonfinite-action requests are refused by the plant with
  `state_advanced=false`; the measured state identity remains unchanged.
- Reasoner crash, hang, oversized, malformed, and nonfinite output plus plant replay
  reports all produce gateway-owned exact hold, zero effort, a persistent latch, and
  physical execution authority false.
- Nominal source, exact replay, and installed-package outputs are byte-identical with
  SHA-256 `FA4E1345ADB32429A4BA414F44C686D186D681538D38465B4A97C3203A6C9195`.
  Contact evidence SHA-256 is
  `161A2BB4F5C5E35B35185396516BA940C8FA46797C1A7EB18F2C0EB282879C0B`;
  adversarial evidence SHA-256 is
  `BBC8FE6B41CD1A4CB786A1002BD9F8C4D9EB3EFCB16996FF47C05A0C41B5ED8A`.
- The strict warning-as-error Release build passes. A fresh installed package runs
  the real 30-cycle controller using only installed runtime artifacts. The focused
  CTest passes 1/1 and the complete registered suite passes 384/384 in 862.37 seconds.

## Seal audit

- Gates 1-3: the frozen state/action/goal/lineage protocol, arbitrary-state native
  runner, independent stateful plant, measured-state feedback, and gateway dispatch
  chain pass.
- Gates 4-6: terminal convergence, finite residual reporting, exact state lineage,
  audit hashes, and authoritative measured-next-state behavior pass.
- Gates 7-8: state non-advance, exact latch/hold faults, deterministic replay,
  candidate order, time, sign, rotation, and refinement evidence pass.
- Gate 9: a genuinely contact-bearing future changes measured dynamics without
  bypassing the gateway or impulse ceiling.
- Gate 10: installation, process isolation, strict build, predecessor coverage,
  focused testing, and 384/384 complete regression pass.

Score change: persistent environmental state 97% -> 99% (+0.20), simulator/hardware
integration 53% -> 60% (+0.35), and independent safety supervisor 54% -> 58%
(+0.20). Overall moves from 87.97% to **88.72%** (public shorthand 89%). Actual
training remains 2%.

This establishes one bounded persistent closed-loop virtual embodiment with native
causal action branching, independently measured feedback, and fail-closed software
safety mediation. It does **not** establish learned control, arbitrary robots, global
stability, sim-to-real transfer, real-time scheduling, ROS 2, HIL, real sensors,
real actuators, hardware emergency stops, safety certification, or physical execution
authority.
