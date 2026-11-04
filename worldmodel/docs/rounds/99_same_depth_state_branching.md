# Round 99: Same-Depth State Branching

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-99-same-depth-state-branching.json`  
Evidence SHA-256: `7e77f48855824bef7288252b340cff43ba1b5cdfb4213d0fb395b7435492caee`

## Causal substrate

Round 99 uses four distinct four-action histories in every factorial context,
then branches all twelve programs for four actions. All 2,304 rows have progress
`0.4`. Each of 192 sibling groups has exactly one pre-state digest, while every
context has exactly four distinct anchor-state digests. This removes the depth
proxy present in Round 98.

## Results

- source/untouched aggregate physical error: `0.3358`/`0.2118`, passing;
- current-state ablation degradation: `31.26%`, now decisively passing;
- mechanism-ablation degradation: `-30.52%`; removing mechanism features
  improves error, failing causal mechanism dependence;
- source/untouched ranking regret: `0.1604`/`0.1661`, both above `0.15`;
- untouched Spearman rho: `0.0761`, below `0.40`;
- population, same-depth state diversity, sibling identity, physical authority,
  lineage, strict refusals, and independent reproduction pass.

## Interpretation and next step

The same-depth intervention establishes the missing causal result: explicit
current state is necessary when progress cannot identify the anchor. The full
model now underperforms its no-mechanism ablation because one ridge penalty is
shared across the 136-dimensional state/base block and 108-dimensional
mechanism interaction block. The latter overfits the smaller matched dataset,
especially the held-low-friction fold.

No same-depth branching authority is accepted. Round 100 should retain this
dataset and introduce separately regularized state/base and mechanism blocks,
selected only by whole-friction source folds. It must restore positive mechanism
dependence without weakening state dependence. Fine ranking may then require a
separate pairwise head over the accepted physical predictions. Closed-loop and
hardware authority remain absent.
