# Round 680: Integrated Goal-Conditioned Decision Head

Status: preregistered before dataset construction or training  
Core decision progress: **60.00% (unchanged)**

## Why this round is necessary

Round 679 established a valid closed-loop simulator and counterfactual evaluator, then
tested sixteen combinations of rollout horizon and ensemble uncertainty penalty. None
passed the frozen decision-quality rule. The best development configuration used a
one-step rollout and `0.25` uncertainty penalty.

On untouched development seeds it selected an action within `0.005` utility of the
oracle on `26/27 = 96.30%` decisions and achieved positive pooled advantage `0.00852`.
However, one PickCube interaction had regret `0.290925`, causing PickCube mean regret
`0.032325`, above the `0.005` per-task ceiling. Ensemble uncertainty did not identify
the failure, so adding an abstention threshold would be post-hoc and scientifically
unsupported.

## Architecture decision

The dynamics ensemble remains the physical prediction core. We add one shared,
goal-conditioned action-value head inside the model system. It receives structured
state, goal geometry, embodiment, candidate action, predicted successor statistics,
and ensemble uncertainty. It learns the realized usefulness of physical consequences.

This remains a single deployable model system and checkpoint bundle. It is not three
task-specific policies, and it does not require images, video, 3D generation, or
physical hardware.

Conceptually:

`state + action -> dynamics ensemble -> predicted physical consequence`

`predicted consequence + goal + uncertainty -> shared value head -> action value`

`all candidate values -> calibrated robust selection or abstention`

## Training evidence required

The development simulator will create counterfactual supervision from at least 120
start states per task, eight candidates per state, and eight control ticks per
candidate. Whole episodes—not individual transitions—will be separated into training,
calibration, and development-test roles. The untouched G4 seeds remain sealed.

The head will combine:

- robust utility regression;
- pairwise ranking outside the `0.005` utility-equivalence band;
- masked task-success classification;
- calibrated uncertainty.

The Round 676 dynamics ensemble stays frozen during this repair, making it possible to
attribute improvement to goal-conditioned decision learning rather than silently
replacing the world model.

## Gate to resume G4

Development must show at least 95% epsilon-optimal decisions, positive mean selected
advantage, per-task mean regret no greater than `0.005`, nonconstant decisions on every
task, zero invalid outputs, and candidate-order consistency. Only then may the fresh
90-episode G4 campaign start.

## Dataset completion

The counterfactual development dataset is now complete. It contains 48 whole episodes,
384 structured start states, and 3,072 eight-control-tick candidate outcomes. The split
is exactly 36 training episodes, six calibration episodes, and six development-test
episodes. The fresh G4 role count remains zero.

The initial snapshot-restoration collector was rejected after PushCube diverged by
`3.03302` state units. This exposed hidden contact-solver warm-start state that is not
captured by ManiSkill's public `get_state`/`set_state` vector. The final compiler
therefore uses causal replay: every candidate resets from the episode seed and replays
the complete selected-action history before branching. The completed dataset has zero
causal-replay error and zero selected live/branch error.

Independent verification passes 20/20 checks. Recomputed float64 utilities differ from
stored float32 labels by at most `1.85683e-6`, within the frozen `2e-6` serialization
bound and far below the `0.005` decision-equivalence threshold. The earlier 19/20 audit
is preserved rather than overwritten.

Dataset manifest ID: `369d1099af7956b2f167afdf904e7b8c8e0ca02b6e46f7c42911c85fb5228ea6`  
Verification evidence ID: `041c923e609178b8a319a42a525cc09903f27af0b5e793ce2fd3cb722e935002`

## Integrated-head result

The frozen dynamics features were materialized into `384 x 8 x 477` candidate tensors.
Normalization used only the 2,304 training-role candidate rows, and an independent
rebuild passed 20/20 checks. Three shared 156,161-parameter heads then completed 3,000
fixed terminal steps each on CUDA. No development-test row was accessed during the
9,000 optimizer steps, and training verification passed 16/16 checks.

Calibration opened its six episodes once to fit only the ensemble standard-deviation
temperature. The 48-state development test then passed all six frozen gates:

- epsilon-optimal rate: `48/48 = 1.0`;
- mean oracle regret: `1.73350e-6`;
- maximum oracle regret: `5.34058e-5`;
- mean selected true advantage: `0.00892133`;
- nonconstant selected actions on all three tasks;
- exact candidate-permutation consistency.

Independent recomputation passed 15/15 checks. This repairs the development failure and
permits connection to the live runner. It does not yet satisfy G4 because the untouched
90-episode campaign remains unopened.

Training result ID: `a0947f3d3ccc119da57b156847a90dc3da0fb749b855a4fb0fa272893454a940`  
Development result ID: `83208f32f73f9e1a9181b6ccf8e17da8698a0c942278c0b6f2e220640a0ca440`  
Independent evaluation evidence: `0497f6ab38695f5aae34a1aa111622f8ba744f8a317c178082beac37b64bf40c`
