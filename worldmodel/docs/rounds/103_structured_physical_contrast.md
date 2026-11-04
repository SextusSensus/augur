# Round 103: Structured Physical Contrast

Date: 2026-08-09  
Result: **not accepted (8/12 gates)**  
Evidence: `data/round-103-structured-physical-contrast.json`

Round 103 replaces the 244-coordinate generic expansion with three nested,
SI-grounded physical contrast bases of 58, 110, and 144 full coordinates. It
evaluates eighteen preregistered basis/penalty/consistency candidates using all
7,920 source sibling pairs and whole-friction folds.

No candidate satisfies the source dependence constraints. The diagnostic winner
is the `contact` basis with ridge `100` and absolute-consistency weight `0.1`.
It produces source/untouched normalized regret `0.08872/0.09978`, a substantial
improvement over Round 102 and below both regret thresholds. Untouched Spearman
rho remains `0.17631` versus `0.40` required, so full ordering authority fails.

Source/untouched physical error is `0.24047/0.22411`. Mechanism ablation now
worsens pair error by `2.11%`, an improvement over the negative Round 102 result
but below `10%`. Removing state interactions improves pair error by `10.23%`.
Only four distinct same-depth anchor states exist per physical context, which is
too little support for learning state-action interactions across held frictions.

Antisymmetry error is exactly zero and cycle-closure error is
`1.39e-17`. No structured physical-contrast authority is accepted. The next
experiment must expand the number and physical diversity of same-depth anchor
histories before changing the model again.

Evidence SHA-256:
`67fccb2ce3e075dbbc798143d18046485c7d0195734a3cf8022eede7c9ccf216`.
