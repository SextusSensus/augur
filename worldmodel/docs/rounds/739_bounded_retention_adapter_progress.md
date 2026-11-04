# Round 739: bounded parent-retention adapter progress

Round 739 implemented a 6,081-parameter, candidate-equivariant residual adapter over
the fully frozen Round 736 parent. The adapter starts as an exact identity, emits
exactly zero correction for confident parent states, and is bounded to `±0.25` on
uncertain states.

Three adapter members completed 5,000 optimizer steps each. Training verification
passed 17/17 checks, including exact identity initialization, candidate permutation
equivariance, correction bounds, parent binding, and fit-only role isolation.

The frozen routing rule classified only 1 of 384 fit states as uncertain. This warns
that the adapter may have too little training support, but the threshold cannot be
changed after preregistration.

A fresh evaluation corpus now contains 32 episodes, 256 states, and 2,048 exact
counterfactual transitions. Corpus verification passed 12/12 with zero reset,
restore, and branch errors. Selection is authorized to materialize; calibration
remains sealed.

Fresh selection subsequently activated the uncertainty route on 55 of 128 states.
All three adapter aggregations matched the parent's epsilon-optimal rate but were
microscopically worse in mean regret, so the hard retention rule rejected them and
selected the exact parent:

| Candidate | Epsilon-optimal rate | Mean regret | Retained? |
|---|---:|---:|---|
| Parent lower-confidence bound | 0.984375 | 0.022162132 | yes |
| Adapter mean | 0.984375 | 0.022162281 | no |
| Adapter median | 0.984375 | 0.022162281 | no |
| Adapter lower-confidence bound | 0.984375 | 0.022162281 | no |

Independent selection verification passed 10/10. Calibration is now authorized to
open once with the unchanged parent frozen as the selected candidate.

Fresh calibration then rejected the retained parent:

| Gate | Result | Requirement | Verdict |
|---|---:|---:|---|
| Epsilon-optimal rate | 0.96875 | >= 0.97 | fail |
| Mean regret | 0.038714 | <= 0.01 | fail |
| Transition error ratio | 0.549750 | <= 0.90 | pass |
| Success calibration error | 0.000101 | <= 0.10 | pass |
| Parent retention | exact parent selected | required | pass |

The maximum regret is `4.342598`, showing that the mean-regret failure is dominated
by rare tail events rather than broad weak performance. Independent calibration
verification passed 10/10 under evidence
`2b03013191f00adf31b2dd00fab95fd998a50fba3f26d80e594253822783430c`.
Outer collection remains denied.

Verified progress remains **60%**.
