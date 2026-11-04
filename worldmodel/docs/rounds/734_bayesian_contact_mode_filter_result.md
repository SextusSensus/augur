# Round 734: Bayesian contact-mode filter

Round 734 tested the partial-observability hypothesis from Round 733. A causal
Bayesian filter maintained a posterior over the nine frozen Round 731 member-mode
hypotheses. At each step it used only the previous structured state, the action that
was actually executed, and the newly observed structured state. No future state or
counterfactual oracle outcome entered the belief update.

The fixed selection grid chose observation temperature `0.25` and posterior
persistence `1.0`. Independent selection verification passed 11/11 checks.

| Role | Epsilon-optimal rate | Mean regret | Entropy decrease |
|---|---:|---:|---:|
| Selection | 0.9765625 | 0.007536 | 0.232451 |
| Calibration | 0.9140625 | 0.085816 | 0.231504 |

The frozen calibration evaluation was independently recomputed and verified 11/11.
The entropy gate passed, but both decision gates failed: epsilon-optimal rate was
below `0.97`, and mean regret was above `0.01`. New outer collection and fresh
closed-loop evaluation are therefore denied. Evidence:
`a5ed18e0560455c383af1239e1941996cc0c14060cd71febea6a080119276255`.

## Scientific conclusion

Observed transitions contain persistent information: posterior entropy decreases by
about `0.232` nats on both roles. However, concentrating probability over the frozen
member-mode hypotheses does not reliably identify the action with the best realized
physical utility. The current latent modes are useful proposal generators, but they
are not yet a calibrated causal partition of the environment.

The next repair must separate two questions:

1. Does the posterior predict the next observed transition better than its prior?
2. Does that predictive information identify action ordering and cumulative task
   value?

A post-opening diagnostic may inspect those relationships but cannot authorize a
model. A subsequent candidate must be preregistered on fresh development roles and
should learn a causal recurrent belief state with explicit transition likelihood,
mode calibration, action-ranking, and information-gain objectives. Only a frozen
candidate that passes fresh calibration may enter a new closed-loop campaign.

Verified core progress remains **60%**: G1–G3 are complete; G4–G6 remain pending.
The protected Round 684 acceptance seeds remain unopened, and no hardware was used.
