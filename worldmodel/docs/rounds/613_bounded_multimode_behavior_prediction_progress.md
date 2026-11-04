# Round 613 bounded multi-mode behavior prediction: sealed progress

Status: sealed on 2026-08-17  
ABI: v258  
Package version: 2.17.0

ABI v258 expands every active ABI v257 track into an explicit finite set of
short-horizon physical motion hypotheses: coast, bounded braking, left turn, and
right turn. It preserves identity-history and evidence lineage, emits exact sampled
kinematics, and supplies a conservative ABI v249 constant-velocity tube enclosing
each nonlinear trajectory. Modes are alternatives, not probabilities or intent.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 350/350.
- Focused ABI v249--v258 moving-world reasoning chain passes 30/30.
- Four tracks expand to 16 explicit alternatives; coast, braking displacement and
  velocity, and quarter-turn position/velocity match their closed forms.
- Braking never reverses velocity; stationary input reduces to coast alone.
- Every sampled nonlinear trajectory plus its state uncertainty is contained by its
  exported conservative obstacle tube.
- All 16 tubes are independently evaluated by ABI v249 collision analysis and ABI
  v250 execute/wait/replan reasoning; conservative aggregation yields replan in the
  challenge fixture and never authorizes execution.
- Deterministic replay, parent-order invariance, common time translation, proper
  rigid-frame rotation, and increased-uncertainty monotonicity pass.
- Retired-only input, insufficient capacity, invalid up-axis, clock mismatch,
  certificate tampering, and output aliases fail atomically.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 257 installed public headers match source; nine source headers remain internal.
- ABI v258 header SHA-256:
  `7B43F3CDFC548F2503EE93599E39F0F63C11940B89AC012045A05B6A856A8259`.
- Metadata reports package 2.17.0 and bounded behavior ABI v258.

Score change: scientific direction 87% -> 88% (+0.05), causal search 78% -> 82%
(+0.32), multi-object dynamics 73% -> 78% (+0.50), end-to-end benchmarks 96% ->
97% (+0.04), and onboarding 89% -> 90% (+0.02). Overall moves from 78.07% to
**79.00%** (public shorthand 79%). Actual training remains 2%; training and hardware
milestones remain uncertified.

This is a finite analytical behavior-hypothesis model—not learned intent, calibrated
mode probability, social reasoning, raw perception, long-horizon human prediction,
collision-safety certification, controller authority, real-time proof, hardware
validation, or execution.
