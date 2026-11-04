# Round 735: belief-alignment diagnosis

Round 735 independently verifies that the Round 734 failure is **predictive but not
decisional**. The diagnostic was preregistered after calibration opened, used no new
targets, performed no model selection, and earns no percentage credit.

| Diagnostic | Selection | Calibration |
|---|---:|---:|
| Posterior successor-error improvement | 44.28% | 25.41% |
| Effective hypotheses after observation | 2.39 | 2.55 |
| Adjacent best-fitting hypothesis stability | 35.71% | 52.68% |
| Transition winner agrees with best-action hypothesis | 11.61% | 14.29% |

The posterior is learning something real about the observed transition, but the
hypothesis that best explains an executed transition is usually not the hypothesis
whose action ranking is best. Low entropy is also not a reliable confidence signal:
the regret pattern across entropy quartiles is non-monotonic and changes between
roles.

## Required architectural correction

The next model must not equate a dynamics-mode posterior with a decision-value
posterior. It needs a factorized causal recurrent representation:

1. a dynamics belief trained to predict structured successor distributions;
2. a decision decoder that maps history, dynamics belief, candidate action, and
   predicted physical effects to action value;
3. explicit pairwise action-ordering and calibrated value objectives;
4. later, an information-gain term for dual-control actions.

The repair must use fresh development roles. The opened Round 734 selection and
calibration roles are diagnostic-only and cannot train or select the next candidate.

Independent verification passed 10/10 checks. Evidence:
`fe5e60036af3ad67546d10177db66649926bd3ad439d59f6340056d9fdc404e9`.

Verified progress remains **60%**. G4–G6 remain pending; fresh closed-loop evaluation,
Round 684 acceptance seeds, and hardware remain unopened.
