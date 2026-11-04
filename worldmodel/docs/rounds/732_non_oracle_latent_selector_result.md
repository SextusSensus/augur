# Round 732: non-oracle latent-mode selector

Round 732 tested whether fixed physics-derived rules could select among the nine
latent futures produced by Round 731 without oracle outcomes. Ten rules were frozen
before evaluation: probability-weighted mean, unweighted mean and median, minimum,
worst-three CVaR, maximum, two optimistic standard-deviation scores, aligned-scenario
vote count, and aligned-scenario minimax regret.

Selection used only block 3. Aligned-scenario minimax regret won the preregistered
lexicographic comparison with 97.65625% epsilon-optimal decisions and 0.009410 mean
regret. Independent selection verification passed 12/12 checks.

The frozen rule was then evaluated once on calibration block 4:

| Metric | Result | Required | Gate |
|---|---:|---:|:---:|
| Epsilon-optimal rate | 0.953125 | >= 0.970000 | fail |
| Mean oracle regret | 0.018563 | <= 0.010000 | fail |
| Maximum oracle regret | 0.737886 | — | — |

Independent calibration verification passed 11/11 integrity checks and sealed the
result as rejected. No new outer data were collected.

## Scientific conclusion

Round 731 proved that a low-regret action is usually present among the latent-mode
proposals, but Round 732 shows that a fixed hand-designed robust rule cannot identify
it consistently. The remaining gap is not successor proposal capacity; it is
calibration of relative physical preference between proposals.

The next model should be a permutation-equivariant pairwise preference calibrator
over the world model's predicted mode utilities, probabilities, dispersion, analytic
utility, and candidate action. It must be trained on fit-role counterfactual labels,
selected on block 3, and pass block 4 before any new outer collection. The calibrator
is an action-selection layer over structured predicted futures, not a replacement for
the world model or a raw observation policy.

Independent evidence:
`a219520489a65ddf46246efeda6c0077e5a5bde0a7befd259d718695e58430bd`.

Verified overall progress remains **60%**. G4 still requires a real selector that
generalizes and then succeeds in closed loop. G1–G3 are complete; G4–G6 remain pending.
