# Round 574 kinematic grasp/carry/place provider: progress

Status: sealed  
ABI: v235

## Result

ABI v235 gives gripper and attachment state explicit physical transition semantics
inside the unified nonvisual world model. Exact close removes source support and
creates object-to-robot attachment; carry moves robot and object equally while
preserving relative pose and attachment; stationary open at the declared placement
point removes attachment and creates target support.

Each operation returns an ABI v226 analytic external-provider result and composes
through ABI v228 without committing prediction into persistent memory.

## Verified behavior

- Close creates attachment `600` and deactivates source support `500`.
- Carry translates robot `100` and object `200` from 1 m to 4 m together and retains
  their exact relative transform and active attachment.
- After an observed stop, open deactivates attachment and creates target support `700`
  between object `200` and target surface `400` without release-time movement.
- Relation creation/removal and entity motion have explicit causal-effect receipts.
- Exact probability-one/zero-uncertainty hypotheses preserve input lineage.
- The full close/carry/open sequence composes through memory-conditioned transition;
  prediction remains hypothetical and inputs remain immutable.
- Repetition is byte-identical.
- Outside-grasp close, wrong units, missing attachment, off-target release,
  moving release, stale memory lineage, and output aliasing fail atomically.

## Verification

- Windows MSVC `/W4 /WX` focused: **2/2 passed**.
- Windows Release regression: **290/290 passed** in 167.23 s.
- Ubuntu 24.04 / GCC 13.3 strict focused: **2/2 passed**.
- Linux regression: **291/291 passed** in 95.57 s.
- Linux ASan+UBSan focused: **2/2 passed**.
- Installed SDK consumers pass on Windows and Linux and report ABI v235.
- Installed/source public-header parity: **234/234 identical**.
- ABI v235 header SHA-256:
  `D4ADCEC8939EA1B35A19699EF7F1C08204228C7C895CCD181D2F7BB0E736DC03`.

## Progress effect

- Core contracts/SDK: 94% -> 96% (+0.16 weighted points).
- Multi-object/contact/agent dynamics: 25% -> 30% (+0.50).
- Goal-conditioned planning/policy: 65% -> 68% (+0.24).
- Overall: 48.00% -> **48.90%** (+0.90; public shorthand **49%**).

No persistent-memory, simulator, benchmark, embodiment, perception, safety,
hardware, training, learned-validation, deployment, or onboarding credit is awarded.

## Claim boundary

This is an exact kinematic relation-state provider, not proof of force closure,
frictional grasp stability, finger geometry, inverse kinematics, dynamics, collision
freedom, tracking, safety, perception, hardware execution, task completion, or
generalization. The 50% milestone remains unmet until grasp/place runs in an
observation-backed closed loop and a second materially different embodiment exists.

Machine-readable evidence is in
`data/round-574-kinematic-grasp-carry-place-provider.json`.
