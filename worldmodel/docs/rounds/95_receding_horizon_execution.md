# Round 95: Receding-Horizon Simulated Execution

Date: 2026-08-09  
Result: **rejected (6/9 gates passed)**  
Evidence: `data/round-95-receding-horizon-execution.json`  
Evidence SHA-256: `7ef02a9342309fa0e944915e013d5b5e5fb40d40cff8c57b742686b8ec6a03f6`

## Executed system

Round 95 embeds the accepted ranker in an actual PyBullet feedback loop. Each
policy independently resets, settles, executes the causal fast-push probe,
observes state, generates twelve programs, ranks, checks support, passes every
command through an independent planar dispatch envelope, executes a prefix,
and observes again. Exactly ten post-probe actions are executed. Prefixes
`1,2,5` are compared on source contexts; fixed causal, observable receding, and
idle policies run from independent resets.

The audit covers 48 contexts, four goals, 480 selected-policy source episodes,
288 untouched policy episodes, and deterministic independent regeneration.
Every selected-policy dispatch is supervised and permitted. Synthetic action
identity, duration, workspace, sensor, energy, and unknown-action faults are
refused to idle. The envelope remains simulation-only and non-safety-rated.

## Results

No source prefix is feasible. Diagnostic prefix `2` has the lowest source cost:

- source support retention: `49.83%`;
- source causal cost: `2.64169`, versus fixed `2.64374`, observable `2.65978`,
  and idle `2.65891`;
- source improvement: `0.077%` over fixed and `0.680%` over observable;
- untouched support retention: `38.89%`;
- untouched causal cost: `0.68536`, versus fixed `0.68673`, observable
  `0.71554`, and idle `0.71446`;
- untouched improvement: `0.201%` over fixed, `4.218%` over observable, and
  `4.073%` over idle.

Population, lineage, finite bounded physics, supervised dispatch, oracle
isolation, refusal behavior, and independent reproduction pass. Source
selection, source realized improvement, and untouched realized improvement fail.

## Interpretation and decision

Round 94's fixed-program score is not a time-consistent state-action value. Its
input contains action order, remaining goal, and causal mechanism coordinates,
but not current robot-object geometry or object velocity. Replacing the goal
after executing a prefix therefore cannot express the changed physical state.
Support also falls as remaining goals leave the training rectangle.

Round 95 accepts **no receding-horizon execution authority**. The next model
must be trained for closed-loop decisions using current relative geometry,
object velocity, remaining target, mechanism belief, candidate prefix, and
realized cost-to-go. Source on-policy aggregation and complete-mechanism
validation must precede one untouched audit. Hardware remains unauthorized.
