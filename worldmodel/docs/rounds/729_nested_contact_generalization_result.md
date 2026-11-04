# Round 729: nested contact generalization

Round 729 replaced repeated evaluation on the old three seed blocks with seven new,
role-separated blocks: three fit, one selection, one calibration, and two one-use
outer validation blocks. Collection produced 112 episodes, 896 decision states, and
7,168 exact counterfactual transitions. Reset, restore, and live-branch replay errors
were all exactly zero. Corpus verification passed 15/15 checks and role-separated
tensor verification passed 14/14 checks.

Three preregistered recurrent structured-dynamics objectives completed 18,000 total
optimizer steps using only fit blocks. Independent selection verification passed
14/14 checks and froze the ordering-heavy objective with a 0.5 learned residual blend.
Calibration verification passed 9/9 checks and froze a median utility-disagreement
threshold of 3.806305, splitting calibration decisions 64/64 between learned and
analytic paths. No outer artifact was opened before both freezes were verified.

The two outer blocks were then opened once. Independent replay passed 11/11 checks:

| Outer block | Analytic RMSE | Selected-blend RMSE | Epsilon-optimal | Mean regret |
|---|---:|---:|---:|---:|
| 5 | 1.308271 | 0.868573 | 0.906250 | 0.212270 |
| 6 | 1.359682 | 0.935697 | 0.953125 | 0.083915 |

Structured successor prediction improved on both untouched blocks, but strict
decision gates failed. Fresh closed-loop evaluation remains forbidden.

## Post-open diagnosis

A diagnostic performed only after the terminal rejection showed that the calibrated
fallback was counterproductive. The learned blend alone achieved regrets 0.055198 and
0.056416, while analytic-only achieved 0.229660 and 0.119355. Even an oracle choosing
the better of those two selected actions per state still had regrets 0.051919 and
0.016886. Thus confidence arbitration is not the sole problem: catastrophic tail
actions remain absent from both decision paths in some states.

The required next architecture is probabilistic and risk-sensitive structured
dynamics: multiple independently trained recurrent members, calibrated candidate-
level utility intervals, and lower-confidence-bound or minimax selection trained with
a tail-regret objective. Action-candidate coverage must also be audited separately.
New outer blocks are required for any future generalization claim; Round 729 blocks
5–6 are permanently development diagnostics after their one-use opening.

Independent terminal evidence:
`0759951c2a5b26a4e47950783c96fe959673ff6771c71da29c9000e78d0346f3`.

Verified progress remains **60%**. G1–G3 are complete; G4–G6 remain pending. Protected
Round 684 acceptance seeds remain unopened.
