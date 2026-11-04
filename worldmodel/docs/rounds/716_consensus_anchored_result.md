# Round 716 consensus-anchored result

Round 716 required unanimous agreement among all three corrected depth-two members before lookahead could resolve a one-step near-tie. Otherwise it selected the maximum one-step action.

Integrity passed 10 of 10 checks. The candidate passed nine of ten G4 gates: epsilon-optimal rate was 0.9532, pooled and per-task advantages were positive, all 36 episodes selected multiple actions, and all numerical, causal, permutation, and replay gates passed.

Only per-task regret failed. Pick mean regret was 0.0000018 and Push was 0.00337, both below 0.005. Peg mean regret was 0.08201 despite positive mean advantage, showing a rare but severe contact-sensitive ranking tail. Independent evidence is `7571c36ab956267a812f5ba0fe2b2b1784334b8e52aa5bc11783eb496fbef2c8`.

Round 717 preregisters a task-physics horizon gate. PegInsertionSide uses the verified one-step physical ranking because recursive contact prediction remains discontinuous; Pick and Push retain the unanimous depth-two near-tie refinement. No numerical coefficient is fitted from Round 716.

Progress remains 60% until all ten G4 gates pass on a fresh campaign. Protected Round 684 remains unopened.
