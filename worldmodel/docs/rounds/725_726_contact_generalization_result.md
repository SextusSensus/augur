# Rounds 725–726: cross-domain contact observability

Round 725 tested whether more on-policy contact data could make the memoryless
observed-state residual ranker transfer to unseen PegInsertionSide domains. The
training corpus contained 576 states and 4,608 exact counterfactual outcomes from
three training-only domains. All corpus, feature, and training integrity checks
passed, but every leave-one-domain-out release gate failed.

| Held-out domain | Epsilon-optimal rate | Mean regret | Maximum regret |
|---|---:|---:|---:|
| 0 | 0.911458 | 0.062954 | 5.213524 |
| 1 | 0.864583 | 0.139315 | 3.967279 |
| 2 | 0.937500 | 0.149920 | 4.658978 |

Independent Round 725 evidence:
`93b576aa34e1b280bbeb6541602627a5fc643660a878dd1197d3bce005a67a6f`.

Round 726 then tested the specific partial-observability hypothesis that one-step
structured state and contact-edge deltas were missing. Its 424-dimensional neural
input contained the 227 current observed features, 124 state deltas, 72 edge deltas,
and one initial-step indicator. The frozen analytic physics score remained outside
the neural input. No outcome, actual successor, visual input, rejected development
record, or protected acceptance seed entered the representation.

The temporal features passed 15/15 independent checks. Three fixed-terminal models
completed 12,000 optimizer steps. Their independently recomputed results were:

| Held-out domain | Epsilon-optimal rate | Mean regret | Maximum regret |
|---|---:|---:|---:|
| 0 | 0.911458 | 0.244398 | 9.705273 |
| 1 | 0.864583 | 0.216743 | 9.430920 |
| 2 | 0.921875 | 0.078608 | 3.173962 |

All 14 training-verification checks passed, but the model was correctly rejected.
Independent Round 726 evidence:
`eaf766de94fdff1967d35e74e35fd508dc1e5882c098ed8c85756ed979db1b3d`.

## Scientific conclusion

One-transition feature concatenation does not solve cross-domain contact reasoning.
The evidence now rejects two inadequate explanations: insufficient same-form data
and missing first-order state velocity alone. The next architecture must estimate a
persistent latent physical belief—such as friction, compliance, alignment bias, or
contact regime—from a sequence of observations and actions, then condition dynamics
and decisions on that belief. It should be validated first by leave-domain-out
system-identification accuracy and action regret. Fresh closed-loop evaluation stays
forbidden until those gates pass.

Verified overall progress remains **60%**: G1–G3 are complete; G4–G6 remain pending.
The protected Round 684 acceptance seeds remain unopened.
