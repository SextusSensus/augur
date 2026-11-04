# Round 176 — Trajectory-Derived Causal Quantities

Round 176 removes prepared causal summaries from the input boundary. It derives
terminal state, discounted causal persistence relative to a declared same-action
reference, and maximum expected constraint cost from 264 complete four-step
structured trajectories. Calibration and held-out trajectories remain separate
hash-bound artifacts.

The downstream frozen calibration pipeline retains 100% held-out action
agreement, zero regret, zero hazard merges, and approximately 70.8% branch
compression. Reference branches have exactly zero derived persistence. Unit,
reference, depth, probability, and non-finite attacks are refused.

The trajectories remain analytical and the physical resolution scales are
declared rather than estimated from sensors. This establishes the derivation
mechanism, not learned causal attribution or real-world validity.
