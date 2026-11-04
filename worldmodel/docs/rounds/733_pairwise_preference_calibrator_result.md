# Round 733: learned pairwise preference calibrator

Round 733 tested whether a learned permutation-equivariant action-selection layer
could identify the low-regret proposals contained by the Round 731 multimodal world
model. Each candidate was represented by 27 structured features: nine member-mode
physical utilities, nine mode probabilities, frozen analytic utility, and the
eight-dimensional candidate action. Actual successor, reward, success, and utility
labels were excluded from inference features.

Role-separated feature materialization passed 13/13 checks. Three calibrators trained
for 18,000 fixed optimizer steps using fit data only; training verification passed
14/14 checks. Mean aggregation was frozen after selection and independently verified
10/10.

The calibrator generalized poorly:

| Role | Epsilon-optimal rate | Mean regret | Maximum regret |
|---|---:|---:|---:|
| Selection | 0.953125 | 0.072672 | 7.467346 |
| Calibration | 0.921875 | 0.098100 | 2.114868 |

Calibration rejection passed 11/11 independent checks. No new outer data were
collected.

## Scientific conclusion

Round 731 proves that alternative latent futures contain good actions, while Rounds
732–733 show that neither fixed robust rules nor a supervised preference head can
reliably determine which latent future will occur from the current information. This
is evidence of partial observability, not merely a weaker classifier.

The required next step is belief-space physical reasoning: update a persistent
contact-mode posterior from observed state/action transitions and plan actions for
both task progress and information gain. In control terms, the system needs a small
POMDP or dual-control loop rather than another one-step state-to-action scorer.
Validation must measure mode-belief calibration, information gain, cumulative regret,
and closed-loop task decisions separately.

Independent evidence:
`479e61c18a70cff07b5da5c8c8d89cf21d7d806a60dd70e2ca3a1923c84fa9ad`.

Verified progress remains **60%**. G4 is pending; new outer collection and fresh
closed-loop evaluation remain forbidden. Protected Round 684 seeds remain unopened.
