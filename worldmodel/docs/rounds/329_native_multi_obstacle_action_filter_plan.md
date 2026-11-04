# Round 329 preregistration: native multi-obstacle action filter

Round 328 certifies one candidate relative segment against one obstacle. Build a
fixed-capacity C++17 proposal filter that composes the same kernel over multiple
candidate actions and obstacle beliefs without granting execution authority.

The filter must accept caller-owned, fixed-capacity arrays of candidate action
segments and obstacle states, preserve candidate order, evaluate every declared
action-obstacle pair, and return per-action safety, minimum margin, first blocking
obstacle, and evaluated-pair counts. An action is admissible if and only if every
required obstacle certificate is safe. Empty obstacle sets, invalid members,
capacity overflow, partial work, and missing configuration must have explicit,
fail-closed semantics.

The sealed harness must test:

1. exact decision parity with an independent Python all-pairs composition across
   safe, mixed, all-blocked, empty, and near-boundary fixtures;
2. obstacle-permutation invariance of action decisions and margins while retaining
   an explicit source obstacle identity for witnesses;
3. deterministic candidate ordering, duplicate-action behavior, and exact first-
   blocker tie rules;
4. direct use of the Round 328 geometry and Round 327 configuration bound;
5. invalid, non-finite, missing, and capacity-overflow inputs fail closed without
   returning partially admissible actions;
6. fixed-capacity, allocation-free filtering after initialization with checked
   arithmetic for pair counts;
7. warning-clean deterministic native builds plus empirical scaling and timing
   distributions over declared action/obstacle capacities;
8. proposal-only, hardware-false, execution-false authority.

Passing may establish deterministic native all-obstacle conjunction for bounded-
jerk action proposals. It cannot establish planner optimality, perception quality,
ROS2/DDS behavior, hard WCET, hardware safety, deployment approval, or authority.
