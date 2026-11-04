# Round 575 virtual grasp/place closed loop: plan

Status: preregistered  
Composition: public ABIs v196, v227, v228, v232, v235

## Product gap

ABI v235 predicts close, attached carry, and open/place transitions, but its output is
hypothetical. The grasp/place milestone requires a virtual adapter to apply actions,
freshly observe entity and relation state, update memory independently, and choose
the next operation from that observed state.

## Task and controller

Robot `100` begins at 0 m. Object `200` begins at 1 m with observed source-support
relation `500` to surface `300`. Target surface `400` is at 4 m. A deterministic
phase controller reads only accepted memory:

- source support + robot outside grasp distance -> reach object with ABI v232;
- source support + robot within grasp distance -> ABI v235 close;
- attachment `600` + object outside target tolerance -> ABI v235 carry;
- attachment at target + nonzero observed velocity -> zero-velocity ABI v235 carry;
- attachment at target + observed zero velocity -> ABI v235 open/place;
- target support `700` with no attachment -> success.

After every applied action, structured entity position/velocity observations pass
through ABI v196. Relation evidence uses ABI v227 `DELETE` for disappeared support or
attachment, `NEW` for newly observed attachment or target support, and `OBSERVED` for
retained relations. No predicted next world is committed as memory evidence.

## Preregistered gates

- Nominal reach -> close -> carry -> stop -> open succeeds within six actions.
- At every attached observation, robot/object displacement equality and relative-pose
  invariance are independently checked.
- A deterministic 50% first-carry effect loss is observed and recovered by another
  carry action within seven actions.
- A missed first close remains source-supported, creates no attachment in memory,
  and is recovered only after a fresh observation and retry.
- A three-action budget terminates incomplete with attachment retained and no target
  support; predicted future success is not counted.
- Open is never applied before an observed zero-velocity state at the placement point.
- Success requires observed target support, absent attachment/source support, object
  inside tolerance, and byte-identical replay.
- Prior reach/push/obstacle tasks and focused/full Windows/Linux/sanitizer gates pass.

## Explicit non-claims

This is a one-dimensional exact virtual gripper state machine. It does not establish
force closure, grasp stability, finger geometry, inverse kinematics, dynamics,
collision freedom, safe manipulation, perception quality, hardware execution,
learned competence, or generalization. It does not satisfy the second materially
different embodiment gate.
