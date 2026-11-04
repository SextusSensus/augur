# Round 115 Plan: Recursive Physical Program Rollout

Date preregistered: 2026-08-09  
Status: recursive transition, comparisons, thresholds, and gates frozen

Round 115 changes only candidate evaluation. The accepted Round 113 physical
checkpoint, Round 114 populations, goals, supervisor, baselines, thresholds,
and source-only prefix selection remain frozen.

At each replan, every candidate is truncated to the remaining episode budget
and split into chunks of at most four actions. For each chunk the model predicts
object displacement, terminal velocity, and impulse. The next chunk receives:

`relative_next = relative_now + robot_command_displacement - object_displacement`

Robot command displacement is the exact sum of action velocity times `0.2 s`;
the fixed substrate has actuator gain one and zero command latency. Object
displacement and velocity come only from the physical model. Impulse is summed
nonnegatively. After all chunks, the unchanged external dimensioned objective
scores the recursively predicted terminal outcome. No goal, cost, reward,
ranking, or simulator outcome enters physical inference.

The recursive policy is compared with stationary replanning, the one-shot fixed
program, idle, and Round 114's local dynamic replanning as a diagnostic. Prefix
`{1,2,4}` is selected on the same 45 source contexts. Authority retains Round
114's frozen minimum improvements over stationary (`1%`), fixed (`3%`), and
idle (`10%`) on both the full source population and the joint untouched
velocity/friction population. All initialization, supervision, energy,
lineage, refusal, oracle-isolation, and reproducibility gates remain.

Passing would establish bounded recursive model-based control advantage in the
isolated simulator. It would not establish hardware safety, broad task or
embodiment transfer, or deployment authority.
