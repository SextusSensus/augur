# Round 573 virtual obstacle-detour closed loop: plan

Status: preregistered  
Composition: public ABIs v196, v227-v234

## Product gap

ABI v233 can remove locally blocked velocity candidates, but Round 572 deliberately
does not show that the remaining system can choose a detour, update its environmental
state, and reach a goal. A one-call filter fixture or an open-loop scripted path does
not count as an obstacle task.

## Reference task

Point robot `100` starts at `(0,0)` and must reach `(5,0)` within `0.05 m`. Static
axis-aligned box obstacle `300` occupies the declared direct corridor. On every
one-second cycle the reference loop must:

1. observe and persist the robot while retaining the obstacle in memory;
2. derive an obstacle-conditioned local subgoal with ABI v234, then generate
   two-dimensional goal/axis/hold velocity candidates with ABI v231;
3. filter the complete generated set against obstacle `300` with ABI v233;
4. construct ABI v232 self-motion hypotheses and ABI v228 transition alternatives
   only for the admissible actions;
5. choose among those alternatives relative to the derived subgoal with ABI v229
   minimax, while retaining the final task goal as separate trace evidence;
6. apply only that selected action through the virtual point-body adapter;
7. observe the resulting robot state, evaluate ABI v230 feedback, and replan or
   terminate.

ABI v234 must derive its subgoal from the accepted memory, final goal, actor ID, and
ordered obstacle IDs. In the exact reference domain it inflates stationary
axis-aligned obstacle bounds by the declared robot radius, safety margin, and detour
clearance; detects whether the direct actor-to-final-goal segment crosses a bound;
constructs upper/lower two-corner routes; selects the shorter route with an explicit
upper-route tie break; and advances from entry corner to exit corner to final goal
using current observed actor state. The result is proposal-only and grants no path,
collision, safety, control, or execution authority.

The virtual adapter independently evaluates the continuous selected segment against
the inflated obstacle before applying it. It must fail the trial rather than relying
on ABI v233's receipt as proof that execution was collision-free.

## Preregistered acceptance gates

- **Direct-path intervention:** at least one goal-directed or positive-x candidate is
  rejected with blocker identity `300` while a nonzero lateral candidate remains.
- **Derived—not scripted—detour:** the selected entry/exit subgoals and route side
  are reproducible ABI v234 outputs bound to the current memory and final goal; the
  virtual adapter receives only the selected action and contains no waypoint table.
- **Nominal completion:** the robot uses at least one lateral detour, never crosses
  the independently inflated obstacle, and reaches tolerance within eight cycles.
- **Observed replanning:** after a fresh observation, at least one nonterminal cycle
  either receives ABI v230 `replan_required` or converts an ABI v230 local-subgoal
  completion into an explicit higher-level route-phase replan while the separately
  bound final goal remains unmet.
- **Disturbance recovery:** a deterministic 50% reduction of the second applied
  action is observed and recovered within ten cycles without collision.
- **Budget failure:** a two-cycle budget reports incomplete, not predicted success.
- **All-blocked behavior:** a separate enclosing-obstacle fixture produces an empty
  admissible set and terminates without applying an action.
- **Replay identity:** nominal, disturbed, budget-limited, and all-blocked traces are
  byte-identical across repetition.
- **Task isolation:** obstacle `300` remains stationary and robot `100`, rather than
  object `200`, is the observed and controlled goal entity.
- **Regression and build evidence:** prior reach/push gates, focused Windows/Linux,
  ASan+UBSan, and complete Windows/Linux regressions pass.

## Required trace evidence

Each cycle records prior and observed 2D positions, generated/admissible/blocked
counts, selected action identity/vector, blocking obstacle identity, minimum
clearance receipt, independent segment-clearance result, prediction, feedback,
replanning, applied effect scale, final-goal identity, derived-subgoal identity,
route side, and route phase.

## Explicit non-claims

Passing establishes one deterministic closed-loop point-body detour in an exact,
stationary, axis-aligned virtual scene. It does not establish global path planning,
maze completeness, moving-obstacle prediction, articulated geometry, dynamics,
self-collision freedom, controller tracking, safety authorization, learned
generalization, sensor perception, or hardware execution.
