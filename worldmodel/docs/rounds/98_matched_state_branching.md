# Round 98: Matched-State Counterfactual Branching

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-98-matched-state-branching.json`  
Evidence SHA-256: `c051fbf947a04fc034b34e54ffa59b6a6db0c06a811a6657cfda4adc3f9ecccb`

## Substrate

Round 98 independently resets and replays four anchor histories for every one
of 48 factorial contexts. At each anchor it branches all twelve candidate
programs for four executed actions. The resulting 192 groups contain exactly
2,304 rows: 1,440 source and 864 untouched. Every group has twelve siblings and
exactly one canonical pre-state digest, proving exact replay identity.

## Results

- source/untouched aggregate physical error: `0.2083`/`0.1551`;
- mechanism-ablation degradation: `44.65%`, passing;
- state-ablation degradation: `4.03%`, below `10%`;
- source/untouched analytic ranking regret: `0.08727`/`0.12291`, both passing;
- source/untouched Spearman rho: `0.1355`/`0.1653`; untouched correlation fails
  the `0.40` requirement;
- sibling identity, population, continuity, source selection, physical error,
  mechanism dependence, strict refusals, lineage, and reproduction pass.

## Interpretation

Matched sibling branching fixes action/state crossing within each anchor and
restores low ranking regret. The four anchors still have unique history depths
`0,2,4,6`. Because progress remains an input, a no-state model can identify the
anchor from depth and recover much of its mean outcome. Thus the dataset retains
a state proxy even though sibling state identity is exact.

No matched-state authority is accepted. Round 99 must use multiple physically
different histories with the same depth, or remove/cross progress, while keeping
the exact twelve-sibling replay contract. It should separately address fine
within-group ordering after state dependence is established. Closed-loop and
hardware authority remain absent.
