# Rounds 698–699 robust and recursive planning results

Rounds 698 and 699 reject two parameter-free attempts to repair the remaining G4 failure. Verified research-to-product progress remains 60%, and Round684 remains unopened.

Round698 used the minimum predicted utility across the flat, graph, and arbitrated physical models. It was intended to reject rare false optimism that arbitration-member variance missed. The campaign was rejected at runtime because the conservative rule selected an action that produced no structured-state change. No accepted campaign report exists. This demonstrates that worst-case one-step selection can freeze embodied behavior.

Round699 implemented a genuine depth-two causal tree: eight first actions, eight feasible second actions per predicted successor, and terminal prospective utility over 64 branches. It used no simulator outcome during planning, no learned policy or value head, no discount, and no new trainable parameter. Integrity verification passed 10 of 10 checks, but performance fell sharply: epsilon-optimal rate was 0.838951 and mean regret was 0.248941. PegInsertion mean regret reached 0.601206. Only 7 of 10 G4 gates passed.

The result isolates model compounding error. Round695 was trained and validated for one-step successors; recursively applying it moves the second prediction off the training distribution. A longer search horizon cannot provide better reasoning when the transition model is not multistep-consistent.

The next required path is learned rollout consistency using training-only sequential trajectories. Round691 contains 72 eight-decision training episodes, yielding 504 adjacent two-action sequences. For each sequence, a new two-step relational residual model can learn the difference between the recursively predicted terminal state and the true terminal state. Round697–699 evaluation traces remain forbidden from this training.

