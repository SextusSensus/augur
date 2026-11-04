# Round 569 virtual push closed-loop reference: plan

Status: preregistered  
Target: first multi-cycle reference application over public ABIs v196 and v227-v231

## Product gap

The repository has separately tested world-state ingress, persistent memory,
memory-conditioned transition prediction, minimax action proposal, observed
feedback, and goal-directed candidate generation. It has not yet demonstrated
that these contracts form a coherent observe-predict-select-act-observe loop on
one task. This round closes only that integration gap; it does not claim general
robot competence.

## Reference task

A deterministic one-dimensional virtual robot pushes object `200` toward a
declared target position. Robot `100`, object `200`, their frame, action space,
clock, and observation lineage remain explicit. At every control cycle the
runner must:

1. ingest the simulated object position as a structured observation;
2. update persistent world memory;
3. generate velocity candidates from memory and the goal;
4. predict one transition per candidate from the same memory certificate;
5. select one proposal with the finite minimax planner;
6. apply only the selected action through the virtual task adapter;
7. ingest the resulting observation and update memory;
8. classify observed feedback and either terminate or replan.

Candidate speed is `min(maximum_speed, remaining_distance / duration)`, so the
candidate generator can approach the goal without requiring a hidden controller.

## Preregistered acceptance gates

- **Nominal completion:** starting at 0 m, target 5 m, maximum speed 2 m/s,
  one-second cycles, and tolerance 0.05 m must reach the goal within four cycles.
- **Observed replanning:** at least one nonterminal cycle must pass through the
  feedback contract and request another proposal.
- **Disturbance recovery:** a deterministic 50% actuator-effect reduction on the
  second applied action must be observed, incorporated into memory, and recovered
  within five cycles without editing the goal or fabricating state.
- **Budget failure:** the nominal task with a two-cycle budget must terminate as
  incomplete rather than report success.
- **Replay identity:** two executions of each scenario must publish byte-identical
  trace and outcome records.
- **Contract use:** the runner must invoke the public ABI functions rather than
  duplicate their prediction, ranking, memory, or feedback logic locally.
- **Build evidence:** focused Windows, Linux, and sanitizer tests plus the full
  registered Windows and Linux regressions must pass.

## Trace requirements

Each cycle records the pre-action memory tick and position, remaining distance,
candidate count, selected candidate/action identities, predicted terminal
position, applied effect scale, observed post-action position, feedback decision,
and whether another proposal was requested. The final record includes scenario,
termination reason, cycles used, final position/error, success flag, and a stable
content identity.

## Failure and non-claim policy

Invalid joins or any rejected ABI call fail the trial; the runner may not silently
fall back to local planning. Reaching the cycle limit is a valid incomplete
outcome. This virtual point-object benchmark does not establish collision safety,
contact fidelity, torque control, perception correctness, hardware deployment,
generalization, learned intelligence, or real-world task success.

