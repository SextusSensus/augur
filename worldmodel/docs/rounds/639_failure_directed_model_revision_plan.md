# Round 639 Failure-Directed Model Revision Plan

Status: preregistered before implementation  
Date: 2026-08-18  
Repository training execution: forbidden  
Repository hardware dispatch: forbidden  
Physical execution authority: false

## Scientific question

Can the exact failures exposed by Round 638 be converted into a fixed, differentiable,
backend-neutral training objective that users can execute on their own data without
editing the model mathematics or weakening evaluation thresholds?

Round 638 returned `request_model_revision`: recurrent H8/H1 drift, H8-obstacle
uncertainty sharpness, and H1 selective-risk ordering failed. Round 639 builds the
revision substrate. It does not alter Round 638 predictions, thresholds, or verdict,
and it does not execute training in this repository.

## Mathematical objective

For horizons `H = {1, 4, 8}`, the base predictive objective is

`L_pred = sum_h w_h [L_state(h) + lambda_event L_event(h) + lambda_nll L_nll(h)]`.

The revision terms are:

`L_drift = sum_(i<j) max(0, e_j - rho_(i,j) e_i)^2`,

`L_sharp = sum_i max(0, r_i - r_max(h_i, regime_i))^2`,

`L_rank = mean_(e_i>e_j) max(0, m - (u_i-u_j))`,

and a paired-intervention preservation term

`L_cf = ||(y_hat(do(a))-y_hat(do(a'))) - (y(do(a))-y(do(a')))||_W^2`.

Here `e` is a differentiable per-sample state error, `r` is predicted uncertainty
radius, and `u` is the scalar uncertainty score. Sharpness is never optimized alone:
proper likelihood and calibration constraints prevent the trivial zero-radius answer.

## Frozen gates

1. Bind the exact Round 638 verdict and three measured failures into one immutable
   revision-objective package.
2. Define a typed batch contract for recurrent factual/counterfactual trajectories.
3. Implement a backend-neutral differentiable reference loss with finite reductions.
4. Penalize excessive horizon-relative drift without hiding absolute endpoint error.
5. Combine proper likelihood, calibration, and sharpness without zero-width collapse.
6. Train uncertainty ordering using pairwise selective-risk ranking.
7. Preserve paired-action counterfactual effect quality during revision.
8. Expose the loss through the existing user-owned training backend boundary.
9. Compile the full revision path from declarative configuration only.
10. Verify installed parity, strict builds, predecessor preservation, and regression.

## Claim boundary

Passing proves revision infrastructure and mathematical implementation. It does not
prove that a model was trained, that the objective improves external data, that the
Round 638 failures are resolved, or that any robot is safe or deployable.
