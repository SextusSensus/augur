# Round 575 virtual grasp/place closed loop: progress

Status: sealed  
Composition: public ABIs v196, v227, v228, v232, v235

## Result

The virtual reference system now completes an observation-backed grasp/place task.
It reaches the object, closes the gripper, carries while preserving attachment,
stops at the target, and opens only after observing zero velocity. Every applied
action is followed by structured observation ingress and persistent entity/relation
memory reconciliation; predicted next worlds are never committed as observations.

## Verified behavior

- Nominal reach -> close -> carry -> stop -> open succeeds in five actions.
- A 50% first-carry effect is observed and corrected with a second carry, succeeding
  in six actions.
- A missed first close retains source support and creates no attachment; fresh
  observation drives a retry and six-action completion.
- A three-action budget ends incomplete with attachment retained and no target
  support, so predicted future success is not counted.
- Attached robot/object displacement is equal and relative pose remains invariant.
- Release occurs only at the target after an observed stationary state.
- Nominal, disturbed, missed-close, and limited traces replay byte-identically.
- Relation evidence explicitly deletes disappeared relations, introduces new ones,
  and observes retained ones; inactive predicted relations are not copied to memory.

## Portability correction

Strict Linux replay exposed uninitialized tail padding in the ABI v232 self-motion
effect-identity key. The key is now zero-initialized before field assignment. Ten
consecutive strict Linux replays and three ASan+UBSan replays confirm deterministic
identity after the correction. This quality fix receives no independent percentage.

## Verification

- Windows MSVC `/W4 /WX` focused: **1/1 passed**.
- Windows Release regression: **291/291 passed** in 209.08 s.
- Ubuntu 24.04 / GCC 13.3 strict replay: **10/10 passed**.
- Linux regression: **292/292 passed** in 130.74 s.
- Linux ASan+UBSan replay: **3/3 passed**.

## Progress effect

- Persistent environmental state: 52% -> 55% (+0.30 weighted points).
- Goal-conditioned planning/policy: 68% -> 73% (+0.40).
- Simulator integration: 24% -> 30% (+0.30).
- End-to-end benchmarks: 33% -> 43% (+0.40).
- Overall: 48.90% -> **50.30%** (+1.40; public shorthand **50%**).

The weighted score crosses 50%, but the 50% milestone remains uncertified: no second
materially different embodiment has yet completed this shared task stack.

## Claim boundary

This is a one-dimensional exact virtual gripper state machine, not force closure,
grasp stability, finger geometry, inverse kinematics, dynamic feasibility, collision
freedom, safe manipulation, perception quality, hardware execution, learned
competence, or generalization.

Machine-readable evidence is in
`data/round-575-virtual-grasp-place-closed-loop.json`.
