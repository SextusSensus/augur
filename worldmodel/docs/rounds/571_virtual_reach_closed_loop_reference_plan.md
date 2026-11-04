# Round 571 virtual reach closed-loop reference: plan

Status: preregistered  
Composition: public ABIs v196, v227-v232

## Product gap

Round 569 proves a closed-loop push in which robot `100` causes object `200` to
move. Round 570 supplies a truthful actor self-motion hypothesis. The milestone still
lacks a closed-loop reach in which the controlled robot itself is the goal entity.
Counting a renamed push would not close this gap.

## Reference task

Robot `100` starts at 0 m and must reach 5 m within 0.05 m. At every one-second
cycle the shared reference loop must observe and persist the robot state, generate
goal-directed velocity actions, construct one ABI v232 self-motion provider result
per action, compose each through ABI v228, select with ABI v229 minimax, apply only
the selected action through the declared virtual adapter, observe the robot again,
evaluate ABI v230 feedback, and replan or terminate.

## Preregistered acceptance gates

- **Nominal completion:** maximum speed 2 m/s reaches tolerance within four cycles.
- **Task distinction:** reach targets and observes robot `100`, uses ABI v232 analytic
  external-provider hypotheses, and leaves object `200` stationary. Push continues
  to target object `200` through the two-entity kinematic-push reference.
- **Observed replanning:** at least one nonterminal reach cycle returns a replan
  decision after a fresh robot observation.
- **Disturbance recovery:** a deterministic 50% reduction of the second applied
  reach action is observed and recovered within five cycles.
- **Budget failure:** a two-cycle reach budget reports incomplete rather than using
  an unobserved predicted third cycle as success.
- **Replay identity:** nominal, disturbed, and budget-limited reach traces and
  outcomes are byte-identical across repetition.
- **Regression preservation:** all Round 569 push gates continue to pass.
- **Build evidence:** focused Windows, Linux, sanitizer, and complete Windows/Linux
  regressions pass.

## Trace additions

Every cycle records the goal target entity and transition reference kind in addition
to the existing ticks, positions, candidate/action identities, prediction, applied
effect, observation, feedback, and replan fields. These fields make task-provider
substitution observable in the evidence rather than inferred from test names.

## Explicit non-claims

This point-robot reach does not prove inverse kinematics, articulated-body motion,
dynamic feasibility, collision avoidance, trajectory tracking, safety, real sensor
perception, hardware execution, learned policy quality, or broad task generalization.

