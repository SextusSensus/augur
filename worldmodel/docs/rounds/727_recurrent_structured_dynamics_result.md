# Round 727: recurrent structured dynamics

Round 727 corrected the interpretation of the Round 725 data before modeling. The
three partitions are random-seed blocks under one unchanged ManiSkill physics
configuration, not distinct friction or compliance domains. Therefore, supervised
domain-parameter classification would not be identifiable or scientifically valid.

The preregistered replacement was a recurrent action-conditioned world model. A GRU
encoded only the causal structured-state, structured-edge, and executed-action
prefix. A candidate-conditioned dynamics head predicted a 124-dimensional structured
successor residual around the frozen analytic ensemble mean. Actual successors,
utilities, rewards, successes, images, video, and future actions were excluded from
the inputs.

The 4,608-transition tensor passed 15/15 independent checks. Three leave-one-seed-
block-out terminal models completed 18,000 optimizer steps. Independent checkpoint
replay passed 14/14 checks.

| Held-out seed block | Analytic normalized RMSE | Recurrent normalized RMSE | Improved | Epsilon-optimal | Mean regret |
|---|---:|---:|:---:|---:|---:|
| 0 | 1.377057 | 0.478496 | yes | 0.895833 | 0.257778 |
| 1 | 1.799160 | 1.291223 | yes | 0.854167 | 0.316164 |
| 2 | 1.376066 | 0.642381 | yes | 0.953125 | 0.080139 |

The recurrent model improves structured successor prediction on every unseen seed
block, which supports persistent history as a useful world-model representation.
However, it fails the action gates badly. Average state reconstruction assigns too
little importance to the small pose/contact coordinates that dominate Peg utility;
better global dynamics RMSE is therefore not sufficient for better control.

The next experiment must retain structured successor prediction while adding a
differentiable, physics-derived decision-sensitive objective: Peg head-in-hole frame
violation, anchor drift, and pairwise candidate ordering. This is not permission to
replace the world model with a direct policy ranker. Both successor accuracy and
decision quality must remain separately gated.

Independent evidence:
`df3efca52befad8a859efba0a260260c1b439392c5e753ea1784408f57319d35`.

Progress remains **60%**. G4 is pending, fresh closed-loop evaluation is forbidden,
and protected Round 684 acceptance seeds remain unopened.
