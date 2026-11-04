# Round 728: decision-sensitive recurrent dynamics

Round 728 retained the Round 727 recurrent structured world model and added two
physics-derived training objectives without adding a policy head: exact Peg
head-in-hole/anchor-drift utility consistency and pairwise candidate ordering.
The differentiable utility matched the established NumPy reference over all 4,608
counterfactual transitions within `1.90e-5` float32 error and passed 7/7 checks.

Three leave-one-seed-block-out models completed the preregistered 18,000 terminal
optimizer steps. Independent replay passed 16/16 checks.

| Held-out block | Analytic RMSE | Learned RMSE | Epsilon-optimal | Mean regret |
|---|---:|---:|---:|---:|
| 0 | 1.377057 | 0.571072 | 0.932292 | 0.155251 |
| 1 | 1.799160 | 1.338093 | 0.838542 | 0.276727 |
| 2 | 1.376066 | 0.670903 | 0.937500 | 0.116246 |

Successor prediction again improved over the analytic baseline on every unseen seed
block. Compared with Round 727, mean decision regret improved on blocks 0 and 1 but
worsened on block 2. All decision release gates still failed, so the experiment was
correctly rejected and no fresh closed-loop campaign is permitted.

## Interpretation and required path

The result supports decision-sensitive structured dynamics but shows that the current
576-state dataset is too small and heterogeneous to select a stable objective balance
using the same three blocks repeatedly. Further loss-weight tuning against these
blocks would turn them into development data and overstate generalization.

The next valid experiment must collect additional training-only seed blocks and freeze
a nested protocol before collection:

1. use inner training blocks to choose among a small preregistered set of objective
   balances or analytic/learned arbitration rules;
2. reserve new outer seed blocks for one-use validation;
3. require both structured successor improvement and strict decision regret;
4. retain abstention or analytic fallback when the learned contact belief is outside
   its calibrated support;
5. keep the protected Round 684 acceptance seeds unopened until G4 is reproducible.

Independent evidence:
`83e6e0d5f643f042f28693d05ba86b556fce22a6b95233c4d809a8a0430e282c`.

Verified progress remains **60%**: G1–G3 complete, G4–G6 pending.
