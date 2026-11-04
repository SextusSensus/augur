# Round 82: Causal Calibration Probe

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-82-causal-calibration-probe.json`

## Experiment

Round 82 searches all 399 one-, two-, and three-action sequences from the
frozen seven-action interface. Selection uses only the 30 source contexts and
only observations produced along each candidate's executed causal prefix.
External contexts, unexecuted branches, sibling outcomes, friction labels, and
context identities are unavailable to the probe estimator.

The selector found 173 feasible candidates. Under the preregistered ordering
(shortest duration, worst held error, mean held error, then physical cost), it
selected one `fast_push` action lasting `0.2 s`.

## Results

- held-source friction MAE: `0.0385`;
- held-source worst absolute error: `0.0869`;
- untouched unseen friction MAE: `0.0255`;
- untouched unseen maximum absolute error: `0.0624`;
- geometry-averaged Spearman rho: `1.000`;
- maximum probe energy: `0.2914 J` against `0.30 J`;
- mean cumulative normal impulse: `0.4773 N s` against `1.0 N s`;
- cumulative action norm: `1.35 m/s` against `3.0 m/s`.

The same-length idle probe raises held error by `923%`, and a geometry-only
decoder raises it by `886%`. All lineage, isolation, cost, identifiability,
ablation, strict-refusal, and child-process reproducibility gates pass.

## Scientific interpretation

The offline Round 81 mechanism signal can be recovered from one short causal
interaction rather than an exhaustive counterfactual tree. This is active
system identification: the agent perturbs the environment, observes the
physical response, and updates an episode-level belief about dynamics.

This does not mean the system knows friction directly. Friction is the
controlled evaluation target used to test whether the observable fingerprint
tracks a hidden physical mechanism. The deployed interface exposes the
fingerprint and frozen decoder artifact, not simulator metadata.

## Accepted claim and boundary

Round 82 accepts **simulated causal calibration-probe and online episode-
physics identifiability** on the frozen factorial benchmark. The decoder is an
audit instrument, not yet part of an authorized robot controller. There is no
latent-conditioned transition, recursive rollout, planning, policy, real-world
probe safety, hardware, or deployment authority.

## Next falsifiable step

Condition a transition model on the causal probe fingerprint. Train and select
only with source friction values, hold out entire friction values, freeze the
model, and test whether the latent improves physical transition prediction on
untouched friction values while preserving Round 75 teacher-forced authority.
