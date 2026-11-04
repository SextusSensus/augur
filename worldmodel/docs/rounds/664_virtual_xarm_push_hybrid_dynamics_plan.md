# Round 664 — Virtual-xArm Push Hybrid Dynamics

Status: **stopped at Gate 2; semantic lineage insufficient**

Entry score: **96.59%**. Predecessor seal:
`c809ed1024fa4aaf5259566db0bb1421212a4d57fadeecacec6cd05d4ebe1cfb`.

## Why this round

Round 663 showed that learning the complete next-state residual can underperform a
simple controller-derived baseline when the action already encodes a strong physical
prior. The remediation is not to tune on the opened xArm test episodes. It is to test
a more general hybrid factorization on an untouched task:

\[
\hat s_{t+h}=F_{\mathrm{analytic}}(s_t,a_t;\theta)
                +R_\phi(s_t,a_t,F_{\mathrm{analytic}},e),
\]

where the analytic term is selected from the typed action semantics and the learned
term predicts only the unexplained dynamics. For absolute targets the analytic term
may be a fitted servo; for normalized increments it may be an action integrator. The
analytic-only prediction is always a first-class baseline, never hidden inside the
learned model.

The locally cached `lerobot/xarm_push_medium` revision supplies 800 previously unused
25-step simulated episodes. It is a cross-task, virtual-experience source. It is not
real-robot or hardware evidence, despite the xArm-shaped simulator.

## Scientific rules

1. Bind the exact Round 663 negative-result seal, immutable dataset revision, six-file
   nonvisual cache, licensing, and virtual-only claim boundary.
2. Trace the exact dataset-generation and conversion lineage before assigning meaning
   to the four state or three action coordinates. Generic `motor_N` labels are not
   accepted semantics.
3. Stop before split or training if simulator version, state meaning, action meaning,
   coordinate frame, units, control interpretation, or timing cannot be recovered.
4. If semantics qualify, commit episode-disjoint train, calibration, held-out, and
   stress roles before materializing future-state targets.
5. Freeze analytic-only, learned-only, and hybrid analytic-plus-residual models with
   equal information and fair optimizer budgets.
6. Require the hybrid to beat the analytic prior, persistence, learned-only model,
   action permutation, and a task-specialist baseline on untouched episodes and at
   multiple horizons. Report negative transfer and every failed criterion.
7. Recalibrate uncertainty after fitting the final hybrid; a radius inherited from a
   different checkpoint is diagnostic only.
8. Permit no held-out-driven retry. A failed claim is packaged only as proposal-only.
9. Keep all images and videos outside the model and evaluation pipeline.
10. Seal source/install parity and the full regression without granting hardware,
    safety, deployment, or physical-execution authority.

## Gate sequence

1. Immutable virtual-xArm push source and claim boundary.
2. Historical simulator/converter semantic trajectory audit.
3. Episode-role and target commitments.
4. Typed hybrid transition tensorization.
5. Analytic-prior identification using training only.
6. Hybrid/learned-only experiment preregistration.
7. Calibration and conditional training.
8. One-time held-out and stress evaluation.
9. Honest provider package.
10. Reproducibility and regression seal.

## What success would and would not mean

Success would establish nonvisual cross-task transfer to a virtual xArm push system
under a stronger analytic-plus-learned factorization. It would not establish real
xArm transfer, raw environment perception, contact-state observability, hardware
control, independent safety, deployment approval, or general physical intelligence.

## Executed result

Gate 1 passes 16/16 checks and registered test #643. It verifies the exact public
revision, six-file nonvisual cache, 800 episodes, 20,000 frames, 15 Hz timing, and
the virtual-only claim boundary. Evidence identity:
`486d6dadd0dc38feb1eab3d8300d36474f5ef222aaa903d7f3f037f098745d26`.

Gate 2 passes its audit harness 15/15 and registered test #644, but the scientific
verdict is a fail-closed stop. The original archive and raw push buffer are now
content-addressed. The exact historical LeRobot converter merely copies
`observations.state` and `actions`; it does not label their coordinates. The raw
archive predates the public gym-xArm Push implementation. That later candidate
returns a 3-D push state while its base controller requires a 4-D action, whereas
the dataset publishes a generically named 4-D state and 3-D action. No authoritative
generation wrapper or semantic manifest connects these interfaces.

Consequently all eight required items—state/action meanings, frames, units, control
interpretation, and sample/action timing—remain unresolved. Dimensional resemblance
or empirical correlation may not repair provenance. Gates 3–10 were not entered;
no roles, targets, held-out values, inference, or training were opened. Gate 2
evidence identity:
`6187055153e7f54659cc30c10860d1c99e09ad517f78f6a72715ccc1c2cc95b1`.
Overall progress remains 96.59%.
