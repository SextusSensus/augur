# Round 86: Long-Horizon Uncertainty and Abstention

Date: 2026-08-09  
Result: **rejected (9/10 gates passed)**  
Evidence: `data/round-86-long-horizon-uncertainty.json`

## Independent substrate

Round 86 generates 576 fresh ten-step episodes over 48 factorial contexts and
12 fixed action programs. The resulting 6,336 transitions include 576 probes
and 5,760 post-probe targets. State continuity, finite physics, maximum energy,
exact counts, and independent regeneration pass.

The initial all-fast constant program was refused for leaving the declared
workspace before any dataset or metrics existed. The preregistration records
its replacement by bounded pulse/sweep programs; no scientific threshold was
changed.

## Closed rollout result

The frozen Round 84 model receives one observed probe outcome, then recursively
predicts ten actions with fixed latent and depth saturation at two.

- horizon-10 improvement over observable fallback: `13.45%` source and
  `20.72%` untouched;
- horizon-10 improvement over persistence: `11.68%` source but `-2.04%`
  untouched;
- horizon-10 growth ratio: `3.56x` source and `3.35x` untouched;
- untouched horizon-10 contact balanced accuracy passes its gate.

The untouched persistence requirement is the only failed gate. The model keeps
its causal-latent advantage over an identically recursive observable model, but
accumulated absolute-state drift eventually loses to a static predictor.

## Uncertainty and support

Source 90th-percentile marginal residual envelopes cover `92.03%` of untouched
position/velocity components. A 99th-percentile source feature-support threshold
retains `99.17%` of nominal untouched states and rejects both far-workspace
synthetic states. These results validate this empirical uncertainty/support
instrument on the fixed benchmark, but cannot authorize the failed rollout.

## Decision and next step

Round 86 accepts **no long-horizon uncertainty authority** because prediction
quality and uncertainty must pass together. Round 85 remains the recursive
authority boundary.

The next experiment should preregister horizon-aware conservative state updates
or residual anchoring selected only on source sequences, with persistence as an
explicit fallback. It must preserve the causal-latent advantage and pass the
unchanged untouched horizon-10 comparison before planning.
