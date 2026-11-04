# Round 576 two-embodiment grasp/place: progress

Status: sealed  
ABI: v236  
Composition: public ABIs v196, v227, v228, v232, v235, v236

## Result

The same nonvisual memory-driven grasp/place controller now operates through two
materially different virtual bodies without a core fork. ABI v236 maps canonical
interval actions through a declared rectangular matrix, preserving target channel,
unit, schema, adapter, embodiment, action-space, and action lineage.

## Adapter result

- Implements `a = M u` with sign-correct interval lower/upper propagation.
- Accepts full-column-rank 2x2 and 3x2 maps; every canonical coordinate and target row
  must participate.
- Prismatic configuration emits linear velocity and gripper `[v,g]`.
- Wheel-driven configuration emits left/right angular velocities and opposite-sign
  gripper `[4v,4v,-g]` for wheel radius 0.25 m.
- Bounds violations abstain and clear every command instead of clipping.
- Rank deficiency, duplicate target channel, and nonfinite coefficients reject
  atomically; outputs replay byte-identically.
- Runtime, controller, safety, hardware, deployment, and execution authority remain
  false.

## Shared-task evidence

Both embodiments use the exact same phase selection, world-state representation,
persistent memory reconciliation, reach/grasp transition providers, goal, and success
predicate. Only ABI v236 configuration and virtual plant decoding differ.

- Both complete reach -> close -> carry -> stop -> open in five applied actions.
- Every action passes through ABI v236 before plant application.
- Both refresh entity and relation memory from observations after every action.
- Prismatic and wheel traces are deterministic but retain distinct target dimensions,
  units, channels, adapter IDs, embodiment IDs, action-space IDs, and commands.
- The mobile plant independently reconstructs body velocity as
  `0.25 * (left + right) / 2`.
- A deliberately mismatched wheel pair does not reconstruct the canonical effect and
  is rejected by the independent consistency check rather than counted as success.

## Verification

- Windows focused: **3/3 passed**.
- Ubuntu GCC strict focused: **3/3 passed**.
- Linux ASan+UBSan focused: **3/3 passed**.
- Windows Release regression: **293/293 passed** in 210.85 s.
- Linux regression: **294/294 passed** in 148.90 s.
- Installed SDK consumers pass on Windows and Linux and report ABI v236.
- Installed/source public-header parity: **235/235 identical**.
- ABI v236 header SHA-256:
  `903C2FB24D88C7FB6D409E486E21D12C08D60AEA3AEDE5AE3A203DDBFFFB6E43`.

## Progress effect

- Core contracts/SDK: 96% -> 98% (+0.16 weighted points).
- Cross-robot embodiment adapters: 20% -> 45% (+1.25).
- Simulator integration: 30% -> 35% (+0.25).
- End-to-end benchmarks: 43% -> 48% (+0.20).
- Overall: 50.30% -> **52.16%** (+1.86; public shorthand **52%**).

The 50% coherent-simulation research-prototype milestone is now certified. The next
major gate is the 60% user-operated training/evaluation/export/deployment pipeline.

## Claim boundary

This proves exact deterministic virtual kinematic portability across two actuation
models. It does not prove wheel slip, steering, force closure, inverse kinematics,
dynamic feasibility, collision freedom, safety, perception, real hardware behavior,
learned competence, generalization, or production readiness.

Machine-readable evidence is in
`data/round-576-two-embodiment-grasp-place.json`.
