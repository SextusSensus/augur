# Round 146 Plan: Regime-Aware Equivariant Transition Model

Date: 2026-08-09  
Status: preregistered before implementation

## Objective

Fit the first transition-level model directly on the Round 144 causal traces,
using only Round 145 fit anchors for parameter learning and only calibration
anchors for uncertainty correction. The model predicts physical state change
and contact impulse from current state, action, and identified mechanism—not
pixels, video, renderer state, goals, or future observations.

## Causal transition contract

For each recorded step, inputs are current robot/object positions, current
object velocity, commanded pusher velocity, step duration, the 16-dimensional
pre-execution mechanism fingerprint, cone formulation, prior contact flag and
impulse, and normalized program phase. Targets are object displacement, next
object velocity, contact occurrence, and nonnegative normal impulse. Post-state,
current-step contact, and future program actions are forbidden inputs.

## Frozen model family

- Reflection-structured coordinates feed even longitudinal/impulse heads and
  equivariant odd lateral bases; reflection is architectural, not augmentation.
- Deterministic radial-basis ridge displacement/velocity heads use centre counts
  `{32,64,128}` and ridge values `{1e-5,1e-4,1e-3}`, selected by friction-grouped
  cross-validation within fit anchors only.
- A radial-basis logistic contact head uses the same grouped folds. A nonnegative
  `log1p` contact-conditional head predicts impulse.
- The accepted geometric noninteraction certificate composes exact zero impulse
  before learned contact inference and cannot be overridden by learned heads.
- Bounded residual quantiles are fit on fit folds; only an additive finite-sample
  conformal correction uses calibration anchors. Maximum one-step radii remain
  `{2 m,2 m,3 m/s,3 m/s,5 N s}`.

## Comparators and measurements

Compare with constant-velocity/no-impulse propagation and the unchanged Round
131 predictor where contracts overlap. Report fit/calibration transition error,
contact precision/recall/Brier score, impulse error by contact regime, marginal
and joint coverage, radius, cone, friction, phase, and solver iteration. Report
realized reflection residual separately from architectural equivariance.

## Frozen gates

- exact Round 144 population and Round 145 manifest lineage;
- exactly `97,200` fit and `75,600` calibration transitions;
- no role leakage in fitting, cross-validation, or conformal correction;
- finite predictions and exact certified zero impulse;
- exact model and interval reflection equivariance;
- calibration minimum coordinate coverage at least `0.90` overall and `0.85`
  in every solver/cone group;
- nonvacuous radii within the frozen physical maxima;
- better calibration displacement/velocity RMSE than constant motion and no
  worse contact Brier score than empirical prevalence;
- exact serialization round trip and independent-process reproduction;
- zero reserved off-grid, goal, controller, or future-state input reads.

Passing Round 146 authorizes one-step source-regime transition and uncertainty
inference only. Round 147 must generate reserved off-grid populations after the
model is frozen and test transfer before planning or deployment.

