# Round 86 Plan: Long-Horizon Uncertainty and Abstention

Date preregistered: 2026-08-09  
Status at preregistration: no Round 86 simulation or model audit executed

## Purpose

Test whether Round 85's two-step result extends to ten post-probe transitions,
and whether source residuals can provide honest uncertainty and support-aware
abstention before any planning claim.

## Independent substrate

Generate 12 fixed ten-action programs for every one of Round 81's 48 factorial
contexts. Programs include constant controls, arc alternation, push-retract,
speed ramp, contact search, and mixed control. They are frozen in configuration
and do not depend on model predictions, errors, goals, or utilities.

Each of 576 episodes begins from a fresh simulator initialization and the frozen
one-action Round 82 probe, followed by ten recorded actions. The dataset has
6,336 transitions including probes and 5,760 post-probe targets. Require exact
state continuity, fixed-step protocol, finite energy, and deterministic
independent regeneration.

### Pre-data protocol amendment

The first execution attempt produced no dataset or model metrics because the
simulator correctly refused the all-`fast_push` program for leaving its declared
workspace. Before any successful simulation, the three positive constant
programs and two constant arc programs were replaced by bounded sustain, pulse,
and sweep programs. Sequence count, horizon, action vocabulary, all evaluation
thresholds, and every other rule remain unchanged. This amendment is part of
the preregistration record rather than a response to model performance.

## Closed rollout

Initialize from the observed probe outcome and recursively apply the frozen
Round 84 candidate, its observable fallback, and persistence for ten actions.
Only the first state is observed. History depth saturates at the trained value
`2`; the episode latent remains fixed. Robot state follows the already audited
commanded kinematics. No recorded child object state enters inference.

## Uncertainty and abstention

Using source contexts only, compute per-horizon 90th-percentile absolute
residual envelopes for position and velocity. Evaluate simultaneous marginal
coverage on untouched mechanisms. Build a support score from the maximum
standardized runtime feature magnitude using the frozen checkpoint scaler; the
99th source percentile is the abstention threshold. Nominal untouched retention
must be at least 70%. Synthetic states displaced far outside the workspace must
be rejected completely.

## Gates

Require exact lineage/protocol/counts/continuity, causal closed construction,
finite outputs, candidate horizon-10 aggregate improvement of at least 3% over
the observable fallback and 10% over persistence in both roles, horizon-10
error no more than 5x horizon-1 error, untouched horizon-10 contact balanced
accuracy at least 0.65, at least 80% untouched marginal interval coverage,
nominal retention at least 70%, complete synthetic out-of-support rejection,
sealed source-only calibration, strict refusals, deterministic repetition,
independent regeneration, and immutable upstream evidence.

## Claim boundary

Passing establishes ten-step simulated closed prediction with empirical
uncertainty and abstention on fixed programs. It does not establish calibrated
joint trajectory probability, planning, policy, hardware safety, or deployment.
