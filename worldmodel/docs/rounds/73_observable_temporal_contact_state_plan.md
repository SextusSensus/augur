# Round 73 Observable Temporal Contact-State Plan

Date preregistered: 2026-08-09  
Status: **preregistered before model fitting or metric inspection**

## Hypothesis

The unseen depth-2 position and velocity reversal in Round 72 is caused by
history aliasing within coarse observable interaction regimes. A compact state
of the immediately preceding physical transition can disambiguate contact
phase without exposing tree depth, dataset identity, or simulator parameters.

## Frozen temporal state

Every input contains the nine existing deployed transition fields plus:

- `history_initialized`: false only when no preceding transition is available;
- prior commanded action velocity x/y (`m/s`);
- prior observed object displacement x/y (`m`);
- prior observed object velocity change x/y (`m/s`);
- prior observed force-contact flag;
- prior observed normal impulse (`N s`).

At a root, the flag is false and all prior quantities are exactly zero. At a
non-root node, these quantities are computed from the parent transition only.
On hardware they come from the state estimator and action log. In a virtual
rollout they must come from the preceding model output, a distinction that this
round does not yet claim to validate.

Sequence depth, action names, history names, context, role, friction, lateral-
offset label, goal, utility, current/future target, and oracle future outcome
are forbidden model inputs.

## Frozen model and selection

Retain the exact Round 72 router and its five regimes. Fit independent
position-delta, velocity, log-impulse, and contact heads within each regime.
Use equal total weight for each available source `(context, depth)` stratum.
Select polynomial degree in `{1, 2}` and ridge in `{0.1, 1, 10, 100}` for each
regression head by held-source-context worst-depth RMSE ratio, then mean ratio.
Select contact from the same grid and thresholds `{0.25, 0.5, 0.75}` by
held-source-context worst-depth balanced error, then mean error. Single-class
regimes use the source-global temporal contact head selected by the same rule.
No interpolation-test target
may participate in fitting, selection, routing, or fallback decisions.

## Frozen comparisons and gates

1. exact Round 67-72 lineage, temporal schema/units, router, split, output, and
   source-only selection identities;
2. all 3,192 inputs receive temporal state from exactly zero or one valid
   parent, with exact parent-child continuity and no future read;
3. no forbidden metadata or interpolation-test target read;
4. 100% calibration and at least 70% unseen support at every depth;
5. unchanged position improvement at least `60%/40%` calibration/unseen at
   every depth;
6. unchanged velocity improvement at least `40%/20%` at every depth;
7. unchanged impulse improvement at least `30%/15%` at every depth;
8. unchanged contact balanced accuracy at least `0.85/0.75`, with finite,
   bounded, complete outputs;
9. the temporal model must improve unseen depth-2 position and velocity RMSE
   by at least 10% relative to frozen Round 72, and zeroing history must worsen
   at least one of those two metrics by at least 5%;
10. malformed history, inconsistent initialization, nonfinite history,
    excessive action, metadata injection, changed lineage/router/schema,
    incomplete output, and unsupported inference refuse; the complete result
    reproduces in-process and in a child process while upstream stays unchanged.

## Claim boundary

Passing accepts teacher-forced, observable-history conditional transition
authority on this benchmark. It does not accept autonomous recursive rollout,
planning, policy, hardware safety, broad robotics, or deployment. A separate
closed-rollout audit must replace observed parent outcomes with model outputs.

## Planned artifacts

- `src/temporal_contact_state_model.py`;
- `configs/round73_observable_temporal_contact_state.json`;
- `checkpoints/round-73-temporal-contact-state-model-v0_1.json`;
- `experiments/73_observable_temporal_contact_state_harness.py`;
- `data/round-73-observable-temporal-contact-state.json`;
- `docs/rounds/73_observable_temporal_contact_state.md`.
