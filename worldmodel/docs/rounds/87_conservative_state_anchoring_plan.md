# Round 87 Plan: Conservative State Anchoring

Date preregistered: 2026-08-09  
Status at preregistration: no Round 87 schedule evaluated

## Hypothesis

Round 86 retains latent-conditioned transition value but accumulates absolute-
state drift. A bounded horizon-dependent anchor to the observed post-probe state
may preserve dynamics while preventing long-run displacement divergence.

## Frozen model and data

Reuse the immutable Round 84 checkpoint and Round 86 recorded episodes. Do not
fit any dynamics parameter. For recursive step `h`, after the model proposes
object position and velocity, apply

`x_h = x_0 + alpha_h (x_raw - x_0)` and
`v_h = v_0 + alpha_h (v_raw - v_0)`,

where `alpha_h = max(floor, retention^(h-1))`. Enumerate the exact Cartesian
product of four retentions and three floors, including unmodified retention
`1.0`. Impulse and contact remain direct model outputs.

## Selection and isolation

Evaluate schedules on source episodes only. A schedule is feasible when source
horizon-10 prediction beats persistence by at least 10%, beats the serialized
observable fallback by at least 3%, and grows no more than 5x from horizon 1.
Rank feasible schedules by worst complete-friction horizon-10 aggregate error,
then mean error, stronger persistence improvement, and least anchoring. Freeze
the winner before reading untouched targets.

## Gates

Require exact Round 84/86 lineage and unchanged bytes; exact enumeration and
source-only selection; a feasible frozen schedule; source and untouched
horizon-10 gains of at least 10% over persistence and 3% over the observable
fallback; growth no greater than 5x; untouched contact balanced accuracy at
least 0.65; source-calibrated 90% residual envelopes with at least 80% untouched
marginal coverage; strict runtime refusals, deterministic repetition,
child-process reproduction, and immutable upstream evidence.

## Boundary

Passing establishes conservative ten-step closed simulated prediction on the
fixed sequence benchmark. It is not planning, policy, hardware safety, or
deployment authority.
