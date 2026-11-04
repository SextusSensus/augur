# Round 87: Conservative State Anchoring

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-87-conservative-state-anchoring.json`

## Method

Round 87 freezes the Round 84 dynamics/contact model and the Round 86 ten-step
episodes. It enumerates 12 horizon-dependent anchoring schedules. After each
raw recursive prediction, position and velocity are conservatively blended
toward the observed post-probe state with
`alpha_h = max(floor, retention^(h-1))`.

Selection uses source episodes only and ranks feasible schedules by worst
complete-friction horizon-10 error. The frozen winner uses retention `0.90` and
floor `0.75`; its horizon weights are therefore `1.0, 0.9, 0.81`, then `0.75`
through horizon 10.

## Results

- source horizon-10 improvement over persistence: `38.31%`;
- untouched horizon-10 improvement over persistence: `41.41%`;
- source horizon-10 improvement over observable fallback: `39.54%`;
- untouched horizon-10 improvement over observable fallback: `54.48%`;
- source/untouched growth ratio: `2.49x` / `1.93x`;
- untouched marginal interval coverage: `92.96%`.

All lineage, enumeration, source isolation, feasibility, source and untouched
authority, contact, uncertainty, runtime, refusal, and reproducibility gates
pass.

## Scientific interpretation

Round 86's failure was not a loss of causal physical information. It was an
integration instability caused by unconstrained accumulation of absolute state.
A bounded anchor selected without external targets preserves the latent model's
transition advantage while controlling drift. The anchor is analogous to a
conservative belief prior around the last trusted observation.

## Accepted claim and boundary

Round 87 accepts **conservative ten-step closed simulated prediction authority**
on the fixed program benchmark, with transferable empirical marginal
uncertainty. The anchor depends on the observed post-probe state and has not
been tested beyond ten steps or under observation refresh. This is not planning,
policy, hardware safety, or deployment authority.

## Next falsifiable step

Use the accepted closed model only as a predictor inside a frozen candidate-
action evaluator. Test whether predicted physical outcomes rank short action
programs better than persistence and the observable fallback, with uncertainty-
based abstention and oracle regret measured on held mechanisms. Do not execute
model-selected actions on hardware.
