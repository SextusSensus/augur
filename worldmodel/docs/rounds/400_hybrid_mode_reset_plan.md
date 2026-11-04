# Round 400 preregistration: hybrid contact-mode reset tube

## Objective

Validate a finite sequence containing one declared contact-mode transition by applying a
bounded hybrid reset map between pre-transition and post-transition ABI v63 local tubes.

## Mathematical contract

For a guard-domain interval `G`, pre-mode tube `E-`, reset map interval `R`, and reset
residual `D`, require `E- subseteq G` and propagate

`E+ = R E- (+) D`.

The post-reset tube must lie inside the declared post-mode residual domain and all physical
margins before local post-mode propagation continues. A transition cannot be inferred
from time alone; guard, source mode, target mode, and reset evidence are mandatory.

## Gates

1. replay and byte-bind ABI v63 pre-mode evidence;
2. bind transition ID, source/target modes, guard, reset revision, event sample/time,
   state axes, units, and provenance;
3. require pre-transition tube containment in the full guard domain;
4. propagate interval reset matrices and additive reset residuals outward;
5. require the reset tube to fit target-mode local domains and physical margins;
6. continue a separately replay-bound target-mode residual tube after reset;
7. abstain on guard uncertainty, reset-domain escape, or post-mode constraint escape;
8. reject malformed, nonfinite, missing, duplicate, stale, mode-inconsistent, or
   identity-mismatched transition evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose single-transition, guard, reset, impact, and hybrid-completeness boundaries.

## Claim boundary

Passing will establish one supplied hybrid reset between two local mode certificates. It
will not prove guard detection truth, discover unknown modes, validate unmodelled impacts,
cover multiple/chattering transitions, approve hardware, deliver commands, or authorize
execution.
