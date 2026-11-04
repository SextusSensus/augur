# Round 719: contact residual ranker result

Round 719 is a verified development rejection. Research-to-product progress remains
**60%**, G4 remains pending, and protected Round 684 seeds remain unopened.

The round trained a compact three-member, permutation-equivariant Peg contact expert
on 480 authorized training-role states. It consumed exactly 12,000 fixed optimizer
steps. The expert used only observed structured state, relations, previous/candidate
actions, goal geometry, masks and task identity; predicted-successor features were
excluded. Training verification passed 15 of 15 checks with evidence
`49f20774e20730cb18da3f5b63612ef3241edff3579ee955633051d7112c6fd1`.

The integrated single system retained member-median physical scoring for Pick/Push
and added the median learned contact residual to the mean physical score for Peg.
Fresh evaluation covered 36 episodes and 288 decisions. All 11 integrity checks
passed. Eight of ten G4 gates passed; taskwise regret and all-episodes-nonconstant
failed.

| Task | Mean regret | Mean true advantage | Epsilon-optimal rate |
|---|---:|---:|---:|
| PickCube-v1 | 0.000532 | 0.015368 | 0.989583 |
| PushCube-v1 | 0.000413 | 0.051665 | 0.989583 |
| PegInsertionSide-v1 | 0.107589 | 0.250003 | 0.937500 |

The learned expert changes Peg decisions and raises pooled epsilon-optimal performance
to `0.972222`, but rare Peg errors remain too costly. Because more optimizer emphasis
already failed in Round 687 and the expert fits only training-role states, the next
repair is distributional: collect new Peg-only on-policy training trajectories under
the frozen Round 719 policy and label all eight candidates by exact causal replay.
Round 719 evaluation records remain analysis-only and are forbidden from training.

Independent development evidence:
`47937e1ee4792d81a3b9d48c6fcafce8b8f12dfa47e48f298ae1109f00cf69d0`.

