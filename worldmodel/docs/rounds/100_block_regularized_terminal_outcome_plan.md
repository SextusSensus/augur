# Round 100 Plan: Block-Regularized Terminal Outcome

Date preregistered: 2026-08-09  
Status: no Round 100 model fit or external audit evaluated

## Fixed scope

Reuse the exact Round 99 same-depth branches, physical targets, full/no-state/
no-mechanism features, whole-friction folds, analytic objectives, and authority
thresholds. No simulator branch is added or changed.

## Block penalty

Replace one scalar ridge with a diagonal penalty. Base plus current-state
features receive ridge from `1,10,100`; the mechanism interaction block receives
ridge from `10,100,1000,10000`. Full and no-state candidates evaluate the full
Cartesian product. No-mechanism candidates evaluate the three base penalties.
All target heads share a candidate's two penalties.

Independently select the best no-state and no-mechanism references by worst-fold
physical error, then mean error and penalties. A full candidate is source-
feasible only when its aggregate error is at most 0.50 and each optimized
ablation reference is at least 10% worse. Among feasible candidates minimize
worst-fold error, then aggregate error, base penalty, and mechanism penalty. If
none is feasible, reject without external model selection.

## Gates

Retain Round 99 exact population, same-depth progress, anchor diversity, sibling
identity, immutable lineage, physical error, state/mechanism dependence,
analytic ranking, refusal, oracle-isolation, and reproduction gates. The sealed
external role is opened once after the block penalties are frozen.

Passing authorizes same-depth matched-state four-step physical prediction and
offline analytic ranking only. It does not authorize closed-loop control,
hardware, or deployment.
