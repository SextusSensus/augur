# Round 731: multimodal hybrid-contact capacity

Round 731 first audited whether any decision rule could repair the Round 730 point-
ensemble. Mean, median, maximin, minimax-regret, worst-two CVaR, and pairwise-win rules
all failed on already-opened outer data. Even an oracle choosing among the five member
actions retained regrets 0.026759 and 0.082212. A rare block-1 trajectory caused
persistent failures across macro steps 1–6. This proved that selector changes alone
were insufficient because the correct action was absent from every member proposal.

The replacement architecture used three independently initialized recurrent models,
each with three explicit latent contact modes. It trained mode-specific 124-dimensional
structured successor residuals using best-of-mode dynamics loss, mode likelihood,
expected physical utility consistency, worst-decile ranking, and utility-span-weighted
state sampling. The three models completed 24,000 fixed optimizer steps. Training
verification passed 13/13 checks.

The preregistered capacity test examined the union of the nine member-mode action
proposals on disjoint selection and calibration roles:

| Role | Epsilon-optimal action in union | Oracle-union mean regret | All-mode collapse |
|---|---:|---:|---:|
| Selection | 0.992188 | 0.002463 | 0.000000 |
| Calibration | 0.992188 | 0.000458 | 0.000000 |

Both gates passed and independent verification passed 10/10 checks. This is the first
evidence that the learned world-model representation contains enough alternative
hybrid futures to support the strict decision target. It is not yet a deployable
decision result because the capacity metric uses an oracle only to ask whether a good
proposal exists.

The next round must preregister and validate a non-oracle selector over mode
probabilities, joint mode utilities, pairwise dominance, and minimax regret. New outer
collection remains forbidden until that selector is frozen and independently verified.

Independent evidence:
`87dca99f9252be91e9abce60adc6ec85c4eff7f59e6d88856514894c9fccc4ed`.

Verified overall progress remains **60%** because G4 requires actual closed-loop
selection, not oracle proposal capacity. G1–G3 are complete; G4–G6 remain pending.
Protected Round 684 seeds remain unopened.
