# Round 95 Plan: Receding-Horizon Simulated Execution

Date preregistered: 2026-08-09  
Status: simulator and contract audit complete; no Round 95 policy executed

## Claim under test

The accepted Round 94 causal ranker can be embedded in a bounded
observe-rank-supervise-execute-reobserve loop and reduce realized dimensioned
task cost relative to fixed open-loop, observable-only receding-horizon, and
idle baselines on unseen physical mechanisms.

## Episodes and isolation

Reuse all 48 factorial contexts and four frozen goals. Each independent policy
episode resets PyBullet, settles, executes the accepted `fast_push` causal probe,
and computes the 16-channel fingerprint from that executed transition. The
absolute target is the post-probe object position plus the frozen goal.

At every replan, the controller observes current robot/object state, recomputes
remaining goal relative to the current object, generates the exact twelve
ten-action programs, and ranks them without outcome prediction or oracle reads.
It executes only the selected prefix, then observes again. Total post-probe
execution is exactly ten actions. Prefix length is selected from `1,2,5` using
source contexts only; untouched mechanism episodes are executed after freeze.

The ranker abstains to `idle` outside source goal or six-coordinate latent
bounds. Confidence and residual are inherited from Round 94. Every proposed
action passes through an independent planar simulation envelope checking exact
action identity, duration, speed, projected workspace, finite observation, and
current kinetic energy. This envelope is not safety-rated hardware logic.

## Baselines and realized metric

- causal receding horizon at the source-selected prefix;
- observable-only receding horizon at the same prefix;
- causal fixed open-loop: rank once, execute the chosen ten-action program;
- idle for ten post-probe actions.

Measure terminal position/velocity and cumulative post-probe impulse using the
frozen dimensioned objective. Oracle outcomes never enter inference or dispatch.

## Gates

- exact immutable Round 94, Round 81, Round 63, sequence, and simulator lineage;
- 48 contexts, four goals, four policies, exact ten-action execution, causal
  continuity, deterministic regeneration, and zero external selection reads;
- source-selected prefix has at least 50% support retention and improves mean
  realized cost over fixed by 3% and observable receding horizon by 10%;
- untouched support retention at least 50%, improvement over fixed at least 3%,
  observable at least 10%, and idle at least 10%;
- every dispatched action is supervisor-permitted; malformed, excessive-speed,
  wrong-identity, workspace, invalid-sensor, and energy cases are refused;
- finite bounded physics and independent-process reproducibility.

Passing authorizes only closed-loop receding-horizon execution in this isolated
planar simulator. It does not authorize a general policy, disturbance handling,
real probe safety, hardware, or deployment.
