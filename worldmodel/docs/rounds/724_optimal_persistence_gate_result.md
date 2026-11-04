# Round 724: optimal-persistence gate and cross-seed result

Round 724 prospectively corrected the behavioral gate after Rounds 722–723 showed
that forced novelty causes physical regret. An episode now passes behavior when it
either selects multiple physical actions or every selected decision is within the
unchanged `0.005` epsilon-optimal band. Each task must also select at least two
distinct actions over the full campaign.

The unmodified Round 721 planner was evaluated on 36 fresh episodes. All 11 integrity
checks passed. All 36 episodes passed the corrected behavioral rule, including one
optimal-persistence episode, and campaign diversity was broad: 53/49/54 distinct
selected actions for Pick/Push/Peg.

Nine of ten G4 gates passed:

| Task | Mean regret | Mean true advantage | Epsilon-optimal rate |
|---|---:|---:|---:|
| PickCube-v1 | 0.000950 | 0.001112 | 0.979167 |
| PushCube-v1 | 0.002188 | 0.037551 | 0.978022 |
| PegInsertionSide-v1 | 0.016550 | 0.053151 | 0.958333 |

The corrected behavior gate is validated, but Peg tail performance does not reproduce
Round 721's `0.000454` regret on a new seed domain. Cross-seed contact generalization,
not liveness semantics, is now the sole failure. The next model must pass explicit
leave-domain-out contact ranking before another closed-loop campaign.

Independent evidence:
`06cbe313e1c81cbb106ed50cf9652ed2558244d2e6bcce5ea812f320883547d3`.
Progress remains **60%**, G4 remains pending, and protected Round 684 is unopened.

