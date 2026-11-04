# Round 730: probabilistic risk-sensitive dynamics

Round 730 tested whether epistemic uncertainty from five independently initialized
recurrent structured-dynamics models could repair catastrophic Peg decision tails.
The models were trained only on Round 729 fit blocks for 30,000 fixed optimizer steps.
Training verification passed 14/14 checks.

Selection verification passed 11/11 checks and froze median structured-successor
aggregation with a 0.25 residual blend. Risk calibration verification passed 12/12
checks and froze a lower-confidence utility multiplier of beta = 8.0. Calibration
candidate lower-bound coverage was 99.32%. Only after all choices were frozen were
two new outer blocks collected at seeds 730500–730515 and 730600–730615.

The new corpus contained 32 episodes, 256 states, and 2,048 exact counterfactual
transitions with zero replay error. Corpus verification passed 14/14 checks and outer
tensor verification passed 12/12 checks. The one-use outer result then passed 14/14
independent integrity checks but failed release:

| Outer block | Analytic RMSE | Ensemble RMSE | Lower-bound coverage | Epsilon-optimal | Mean regret |
|---|---:|---:|---:|---:|---:|
| 0 | 1.331539 | 0.745058 | 0.999023 | 0.968750 | 0.045192 |
| 1 | 1.458107 | 0.965475 | 0.998047 | 0.921875 | 0.111669 |

The ensemble improved successor prediction on both untouched blocks and produced
nearly perfect marginal utility lower-bound coverage. Nevertheless, action regret
remained far above 0.005. This rejects the hypothesis that marginal per-candidate
uncertainty plus a lower-confidence score is sufficient.

## Required next path

Action selection depends on *differences* between candidate utilities, including
their correlated errors. Marginal lower bounds can be conservative for every action
while still ordering them incorrectly. The next model must therefore represent the
joint counterfactual distribution or directly calibrate pairwise physical preference
events derived from structured rollouts. Required elements are:

1. joint ensemble covariance or paired member rollouts across all eight candidates;
2. calibrated probability that candidate i physically outperforms candidate j;
3. minimax-regret or CVaR selection over joint candidate outcomes;
4. explicit tail-regret training examples and stratified contact-regime sampling;
5. separate successor, pairwise-ranking, tail-regret, and closed-loop gates;
6. entirely new outer seeds for any future generalization claim.

Independent terminal evidence:
`e50405a009b2191d8b030a8e417888dda8443d4ee1dd272043ad145f98167ef7`.

Verified progress remains **60%**. G1–G3 are complete; G4–G6 remain pending. Fresh
closed-loop evaluation is forbidden and protected Round 684 seeds remain unopened.
