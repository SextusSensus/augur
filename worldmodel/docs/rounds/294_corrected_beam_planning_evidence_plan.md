# Round 294 preregistration: corrected beam-planning evidence

Freeze the Round 293 evidence and planner source hash. Do not change planning
mechanics.

Verify that the chosen seven-push-then-coast sequence has lower total score and
terminal tracking error than eight pushes. Replace the invalid exact upper-bound
expectation with the deterministic beam-fill count
`sum_{d=0}^{H-1} A min(B, A^d)`, which equals 102 for `A=3, B=5, H=8` and is no
greater than `A + (H-1)BA`.

Replay exhaustive-small equivalence, target sensitivity, ordering, frame,
determinism, temporal propagation, unsafe/uncertified pruning, isolation, and
nongranting authority.
