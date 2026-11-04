# Round 142 Plan: Low-Friction Mechanism-Latent Continuity Audit

Date: 2026-08-09  
Status: preregistered before implementation

## Question

Why does observable support shift sharply at friction `0.22` when nearby
friction `0.18` transfers well: does the one-probe mechanism latent jump, or do
full action outcomes jump despite a smooth latent?

## Diagnostic grid

- Frictions: every `0.005` from `0.15` through `0.25`, inclusive (21 values).
- Solver settings: iterations `{50,150,300}` crossed with cone friction
  `{off,on}`.
- Repeat the complete identification grid in two fresh processes.
- Reuse the exact identification protocol: settle, then one `fast_push` probe;
  do not fit a model or execute a controller.

## Measurements

For every setting and friction, retain the complete 16-dimensional fingerprint
and the dimensioned pre/post probe transition used to construct it. Report:

- adjacent-friction latent distance and per-component finite differences;
- adjacent probe-outcome displacement, velocity, contact, and impulse changes;
- cone-on versus cone-off latent and outcome trajectories;
- iteration sensitivity and fresh-process repeatability;
- distance to Round 141 fitted centers after substituting each dense latent into
  the frozen invariant feature contexts;
- localization of the maximum jump relative to `0.18`, `0.20`, `0.22`, and
  source/calibration anchors.

## Frozen diagnostic gates

- 126 complete setting-friction cases per process;
- exact effective initialization and solver acknowledgement;
- exact repeatability of latent and dimensioned probe outcomes;
- finite latents and dimensionally valid probe records;
- exact iteration-invariance where Round 134 established it, reported rather
  than assumed for cone formulation;
- immutable Round 141 lineage and zero outcome-model training, transfer
  selection, goal, or controller reads.

If the latent jumps with a smooth physical probe, the identification
representation must be repaired. If both latent and probe jump, training must
stratify the physical regime or collect denser source support. If the probe is
smooth but full-program outcomes jump, the one-probe latent is insufficient and
the next identification protocol must use multiple interventions.

