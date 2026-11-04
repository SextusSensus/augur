# Round 293: certified beam wrench planning

## Result

**FAIL — 8/10 sealed gates. Planner promotion is withheld.**

## Positive evidence

- At horizon three with width 27, all 27 leaves are retained and the planner
  matches the exhaustive tree with sequence `plus,plus,plus`.
- Eight-step temporal state, gaps, contact memory, and world clock propagate.
- Action ordering and replay are exact; frame-score error is `2.66e-15`.
- Unsafe actions are rejected before expansion.
- Forced physical refusal prunes all three root branches state-free.
- The live world remains unchanged and all plans are proposal-only.

## Failed gates

1. The test required eight consecutive `plus` actions. The returned optimum is
   seven `plus` actions followed by `zero`, which can rationally avoid target
   overshoot under accumulated tracking and terminal costs.
2. The test required exactly 108 expansions using the upper bound
   `A + (H-1)BA`. Actual work is 102 because depth two expands the three root
   nodes before the width-five beam is filled. `102 < 108 << 6561` is stronger
   bounded-work evidence, but does not satisfy the incorrectly exact gate.

The planner source remains frozen. A subsequent evidence round must compare the
returned terminal choice directly and apply the declared expansion formula as
an upper bound rather than an equality.
