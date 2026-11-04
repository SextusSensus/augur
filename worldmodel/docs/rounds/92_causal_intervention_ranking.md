# Round 92: Causal Intervention Ranking

Date: 2026-08-09  
Result: **rejected (10/11 gates passed)**  
Evidence: `data/round-92-causal-intervention-ranking.json`  
Evidence SHA-256: `d8705227471d612fe806e3b4c5a66e89ea39085455294f2806a94ce082f52f8e`

## Experiment

Round 92 removes the algebraic cancellation found in Round 91. Its decision
head receives only ordered actions, goal, and the causal probe latent. It cannot
read predicted or oracle outcomes, costs, interaction traces, friction labels,
or context identifiers. The conditioned model adds latent/action bilinear
terms; the observable ablation is exactly invariant across matched physical
mechanism interventions.

The frozen population has 192 groups and 7,920 source pairs before source-only
near-tie removal, with 3,683 retained. Optimal programs vary across friction in
95.83% of matched source geometry-goal sets and 75% of untouched sets. Ridge
`0.01` and confidence threshold `0` are selected using whole-friction source
validation.

## Results

- source retention, agreement, and normalized regret: `100%`, `70%`, `0.1424`;
- untouched retention, agreement, and regret: `100%`, `77.78%`, `0.09815`;
- untouched Spearman rho: `0.5396`;
- observable-ablation source and untouched regret: `0.1915` and `0.1846`;
- causal-latent regret improvement: `34.52%` source and `88.10%` untouched;
- conditioned versus observable held-source pair RMSE: `0.57155` versus
  `0.61092`, a `6.89%` degradation under ablation;
- observable intervention error, antisymmetry error, and self-difference error:
  exactly `0`.

The causal decision-dependence gate passes decisively, but the preregistered
pair-error dependence gate requires at least 10%. It fails at 6.89%. All other
population, isolation, ranking, algebraic, lineage, refusal, and reproducibility
gates pass.

## Decision and next step

Round 92 accepts **no causal intervention ranking authority**. It demonstrates
that the probe latent changes useful decisions on matched mechanism
interventions, but not enough of the full pairwise cost-margin variance to meet
the frozen scientific claim.

The next experiment should replace the unrestricted 16x14 interaction with a
source-selected, physically interpretable low-dimensional mechanism bottleneck
derived from the already frozen causal-probe decoder. It must retain matched
interventions and the same untouched boundary, and must improve pair error and
decision regret under ablation. No online planning or actuation is authorized.
