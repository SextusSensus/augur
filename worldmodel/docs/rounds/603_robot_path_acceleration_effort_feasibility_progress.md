# Round 603 robot path acceleration and effort feasibility: sealed progress

Status: sealed on 2026-08-17  
ABI: v248  
Package version: 2.7.0

ABI v248 composes the full ABI v244--v247 grasp-decision chain with a declared
rigid-body dynamics model and signed joint-effort envelopes. It recomputes the nested
collision certificate rather than trusting a caller verdict. Joint position,
velocity, and acceleration are derived from the declared minimum-jerk law; the exact
global acceleration factor $10/\sqrt{3}$ is used instead of a node-only maximum.

Inverse dynamics is evaluated over the declared temporal mesh. Continuous effort is
certified only when the caller provides a nonnegative remainder bound that encloses
the effort variation from every time to its evaluated mesh witness. Both positive and
negative signed limits are checked against the entire resulting interval. Missing
continuous bounds produce `UNRESOLVED`, not a feasible label.

The nominal two-joint grasp path retains the 2-second recommendation. A tighter
acceleration limit rejects it analytically; a tighter signed effort limit rejects it
dynamically; missing continuous effort evidence abstains.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v248 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v244--v248 chain: 13/13 passed.
- Independent prismatic inertia-only ($m\ddot q=6$ N) and revolute inertia-only
  ($I\ddot q=0.15$ N m) references match native inverse dynamics.
- Exact minimum-jerk acceleration, signed asymmetric effort limits, missing-remainder
  abstention, tighter-limit monotonicity, denser sampling, nine/17-node refinement,
  and common rigid-frame rotation pass.
- Deterministic pointer-independent replay, nested semantic identities, inactive
  storage, finite/positive bounds, deep aliasing, immutability, and atomic refusal pass.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 247 public installed headers are byte-identical to source; nine explicitly
  internal headers are intentionally not installed.
- ABI v248 header SHA-256:
  `F0F7050F93653195AD12205D322CB7A32E014BED004A16AFB1798B1AECD7C30E`.
- Package metadata is valid JSON, reports version 2.7.0 and ABI v248, and now includes
  the previously omitted discoverability entries for ABIs v232--v247.

Score change: robot physics reasoning 76% -> 79% (+0.36 weighted), goal-conditioned
planning/policy 92% -> 94% (+0.16), cross-robot embodiment adapters 55% -> 58%
(+0.15), independent safety supervisor 30% -> 33% (+0.15), and end-to-end benchmarks
68% -> 72% (+0.16). Overall moves from 66.36% to **67.34%** (public shorthand 67%).
Actual training remains 2%; the formal 60% training milestone remains uncertified.

The positive claim applies only to the declared minimum-jerk joint law, rigid-body
parameters, signed effort envelopes, continuous effort remainder bounds, collision
certificate, and finite horizon. It does not validate real robot identification,
unmodeled loads, feedback stability, thermal endurance, realtime deadlines, safety
certification, hardware, deployment, runtime, or execution.
