# Round 10 Learned-Model Planning And Action Proposal

Date: 2026-08-08

## Decision

Round result: **6/6 PASS**  
Accepted boundary: **receding-horizon learned-model control in four held-out
synthetic planar episodes**  
Project completion: **false**

## Hypothesis

Bounded beam-search MPC through the calibrated learned dynamics can improve
closed-loop task success relative to reactive, random, direct analytical, and
search-matched analytical planners while respecting independent safety and
distribution-shift gates.

## Planner

At every control cycle the planner expands velocity-action sequences through
the Round 09 ensemble:

\[
\hat{s}_{t+k+1}\sim
p_\theta(s_{t+k+1}\mid \hat{s}_{t+k},a_{t+k}),
\qquad k=0,1,2.
\]

The score combines predicted terminal goal distance, intermediate distance,
calibrated uncertainty radius, and action effort. Candidates are rejected when
their calibrated position interval crosses the workspace or their feature
shift score exceeds the validated threshold. The horizon is three, below the
Round 09 demonstrated useful limit of six. The beam width is sixteen.

Only the first selected action is executed. The environment returns the new
state, and the complete search is repeated. This is receding-horizon control,
not open-loop playback.

## Contact Recovery

The first closed-loop attempt exposed a genuine proposal-space failure: after
the robot outran a push object, goal-only actions could not restore contact.
The candidate generator was expanded to include actions directed from robot to
object when contact geometry degrades. Learned rollouts decide whether and when
those recovery interventions improve the object trajectory.

The two test push episodes require 13 and 30 replans. Their selected first
actions contain 6 and 22 direction reversals respectively, and both finish
within the 0.045 m goal tolerance.

## Frozen Closed-Loop Results

| Controller | Runs | Success | Mean steps | Mean final distance | Safety violations |
| --- | ---: | ---: | ---: | ---: | ---: |
| learned MPC | 4 | **100%** | 16.5 | 0.018731 m | **0** |
| reactive | 4 | 50% | 19.5 | 0.222050 m | 2 |
| direct analytical | 4 | 50% | 15.0 | 0.209653 m | 2 |
| analytical MPC | 4 | 50% | 15.0 | 0.214801 m | 2 |
| random | 20 | 0% | 32.0 | 0.771438 m | 0 |

All deterministic baselines solve both reach episodes. Only learned MPC solves
both push episodes.

Analytical MPC uses the identical horizon, beam, action generator, scoring
structure, workspace gate, initial states, goals, control timing, speed limit,
success threshold, and execution budget. It differs only by replacing learned
probabilistic dynamics with a unit-efficiency analytical transition and zero
model uncertainty. Its failure on both push episodes is therefore the primary
search-controlled ablation supporting the learned-model planning claim.

## Safety And Shift Boundaries

- calibrated intervals crossing the workspace are rejected before execution;
- action covariate shift is rejected independently of geometry;
- the environment independently rejects commands above 0.8 m/s;
- learned MPC produces zero safety violations in the held-out trials;
- a planner horizon above the demonstrated six-step range is invalid.

These checks are software benchmark safeguards, not hardware safety
certification.

## Counterfactual And Reproducibility Checks

The same state, goal, configuration, and cycle produce an identical plan.
Changing the goal changes the selected velocity by more than 0.1 m/s. A typical
planning call examines 528 candidate expansions and returns a three-action
sequence with predictions, intervals, OOD scores, dispositions, and rationale.

## Artifacts

- planning and closed-loop environment: `src/control.py`,
- configuration: `configs/round10_mpc.json`,
- harness: `experiments/10_model_based_planning_harness.py`,
- machine evidence: `data/round-10-model-based-planning.json`.

## Critic Note

The evaluation has only four held-out episodes and one planar generator family.
The contact-recovery proposal is human-designed. The ground-truth environment
shares the training generator's simplified contact law and hidden efficiency
range. The random baseline has more runs, but the deterministic comparisons do
not provide statistical confidence intervals. Learned MPC uses exact structured
state rather than a live noisy sensor loop. Workspace and speed checks are not
collision, force, stability, human-proximity, or hardware interlocks.

The result proves neither general robot planning nor sim-to-real control. It
shows that the learned dynamics are useful for closed-loop action selection in
the exact narrow domain where they were trained and evaluated.

## Next Required Proof

Round 11 must introduce multiple embodiment descriptions and held-out dynamics
or kinematic families, compare shared versus specialist models under controlled
data/parameter budgets, measure zero-shot degradation and adaptation data, and
exercise at least one external simulator or hardware-in-the-loop boundary
without changing the reasoning-core contracts.
