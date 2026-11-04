# Round 659 — Pinned External ALOHA Joint-Dynamics Training

Status: **preregistered before split materialization or model fitting**

## Why this round

Round 658 sealed evidence-bound physical-law identification, but the product score
remained at 94.40% because recent rounds used repository fixtures. Round 659 is the
first current-protocol campaign to consume a pinned public robotics dataset, train
learned weights, reserve episode-disjoint evaluation data, and report the result
without visual inputs.

The source is `lerobot/aloha_sim_transfer_cube_scripted` at immutable revision
`c5467ba9059e4c65f27775ced212076980a173fb`. Only the tabular Parquet state/action
shard and metadata are permitted. Video files are forbidden and are not downloaded.

## Scientific boundary

The available structured fields contain fourteen ALOHA joint/gripper coordinates,
fourteen commanded coordinates, timestamps, episode/frame indices, and terminal
flags. The publisher metadata does not declare SI units, measured torque, velocity,
force, contact, cube pose, or hardware provenance. Values therefore remain native
coordinates. This campaign can test learned dual-arm joint-state transition dynamics;
it cannot establish object dynamics, visual understanding, physical causality, real-
robot performance, collision safety, or deployment authority.

## Frozen ten gates

1. Verify immutable publisher revision, Apache-2.0 license, exact file identities,
   metadata, and absence of downloaded visual data.
2. Validate the Parquet schema, 50 episodes, 20,000 finite frames, 50 Hz timing,
   fourteen state/action coordinates, continuity, terminal placement, and task scope.
3. Materialize deterministic episode-disjoint train/calibration/test roles and seal
   blind test-target commitments before fitting.
4. Tensorize causal `(state_t, action_t) -> state_{t+1}` transitions without crossing
   episode boundaries or exposing held-out targets to training.
5. Freeze residual-persistence, action-ablated, and action-conditioned objectives,
   normalization, seeds, compute bounds, metrics, and acceptance thresholds.
6. Execute bounded multi-seed external-data training and retain deterministic learned
   checkpoints selected only from train/calibration evidence.
7. Freeze the selected checkpoint and calibrate joint-wise residual uncertainty using
   calibration episodes only.
8. Open the reserved test targets once, compare against persistence and ablation,
   audit multi-step rollouts, subgroup errors, calibration, and failure cases.
9. Export a content-addressed nonvisual model package and run it through the existing
   provider interface without source changes or physical authority.
10. Replay all evidence, verify clean-install parity, seal the campaign, and update the
    fixed product rubric only for claims actually proved.

## Acceptance direction

Training is accepted only if episode-disjoint test evidence shows useful prediction
beyond preregistered baselines and no split, target, or selection leakage occurs.
Failure is a valid scientific result and must not be hidden by retuning the test set.
No score is awarded merely for downloading, converting, or fitting the dataset.

## Gate 1 result

Gate 1 verifies the exact public Apache-2.0 publisher revision, six required files,
and 2,718,636 bytes. The tabular shard matches LFS SHA-256
`4c74dc47dd06f33105116031d9024abaa1080847dbff99629be01a2d6367e441`.
No video file was downloaded. Sixteen adversarial checks and test #601 pass. Receipt:
`0027652a35ef4f0ea6493d27a1def3152ab34a20c67cdc45d81b7defe07e5b8e`.
Evidence: `a066cd7cba486a7cdb5d65d010aee310feb7c06938be5ec8c29a7f649dfddcd0`.

## Gate 2 result

Gate 2 independently re-hashes the Parquet data and episode metadata, then audits all
20,000 rows. Fifty 400-frame episodes provide 19,950 same-episode transitions; every
14-D state/action vector is finite, frame/global indices are contiguous, exactly one
terminal occurs at each episode end, and timestamp error is at most
`2.2888183615066282e-07` seconds. Post-Gate-1 substitution fails closed. Sixteen
checks and test #602 pass. Receipt:
`8eee15dc4d199ad0bf8879a6b6e7dac76a39e0660ef7eece6c8a23f152c37fb2`.
Evidence: `72c468ed6cbcf3e8bed3a4af21a27647a982b434f245d6b28d30435cf8cb946f`.

## Gate 3 result

Gate 3 applies the frozen SHA-256 episode ranking without inspecting outcomes. It
assigns 35 train, 7 calibration, and 8 test episodes, yielding 13,965, 2,793, and
3,192 transitions. Test episodes are `6, 8, 17, 20, 33, 37, 42, 47`. Test inputs and
next-state targets receive distinct little-endian float32 commitments before fitting;
targets and metrics remain unopened. Public-data blinding is explicitly procedural,
not secret or independent evaluator custody. Sixteen checks and test #603 pass.
Receipt: `33fe2863a85c9bb8b0db68b71c39d938edbc1b6bf4e09a18c973616a376ea703`.
Evidence: `68d9dcece9448389bfb844872307edbed1f9084b1f53ebd91b9ec2f107ad8043`.

## Gate 4 result

Gate 4 materializes 13,965 train, 2,793 calibration, and 3,192 test-input causal
transitions. Each 42-D input contains `state_t`, `action_t`, and
`action_t - state_t`; each available 14-D target is the same-episode
`state_{t+1} - state_t` residual. Eight artifacts total 4,450,672 bytes. No test
target artifact is emitted. Sixteen checks and test #604 pass. Receipt:
`d10c790e1f5fb05b03f4c3280b9c539f259271c54c35712435edbe4a622b3a9a`.
Evidence: `50a16820bb28ce9e35598cd6a30ebfa08c16628e146ce55971c2cd78f4bce4fa`.

## Gate 5 result

Gate 5 freezes one 42-128-128-14 SiLU residual MLP with 23,822 parameters, a
matched 14-128-128-14 state-only ablation, train-only normalization, AdamW,
three seeds, 60 epochs, 256-row batches, calibration-only selection, resource
bounds, baselines, blind thresholds, and uncertainty rules before neural fitting.
The strongest non-neural calibration baseline is a train-only per-coordinate servo
gain at RMSE `0.0064733639`. Sixteen checks and test #605 pass. Receipt:
`8f17c91f9caf1f3ba7e56dce92dfce1d05082a86d68af5976fff47bf093436b6`.
Evidence: `c1ccff3e0a536a97646482b77cb2cd7a6900af94fa1766f8eb7a9a06ce784dda`.

## Gate 6 result

Gate 6 executes all six precommitted neural fits—three action-conditioned models
and three state-only ablations—for 60 epochs and 3,300 optimizer steps each. The
19,800-step CPU experiment selects seed 65901 at native-coordinate calibration RMSE
`0.0004975462`. This is below persistence (`0.0111529594`), the strongest non-neural
servo baseline (`0.0064733639`), and the best matched state-only neural ablation
(`0.0040903298`). Seed RMSE coefficient of variation is `0.009049`, below the frozen
`0.15` maximum. The selected 95,952-byte conditioned checkpoint and 81,616-byte
ablation checkpoint are SafeTensors artifacts. Test inputs and targets were not read.
Sixteen checks and test #606 pass. Training receipt:
`c3e3c1b93b6ab91dd64b7391832f29f200b9bc88562c5439e3b2bde0d9d39702`.
Evidence: `f1785bdab7af78a66ba355daa62d2bde137761751c60a13e235c0127bff768e2`.

Gate 7 must treat uncertainty carefully: model-seed selection inspected the same
calibration role. Any intervals computed from all calibration residuals are therefore
post-selection calibrated diagnostics, not an untouched finite-sample conformal
guarantee. A formal guarantee requires a nested selection/calibration subdivision or
new independent calibration episodes.

## Gate 7 result

Gate 7 freezes fourteen Bonferroni-corrected coordinate radii from 2,793 calibration
transitions. Per-coordinate empirical coverage is `0.9935553`; simultaneous empirical
coverage is `0.9240960`. Because the same calibration role participated in seed
selection, the artifact is labeled `post_selection_empirical_calibration` and makes
no untouched split-conformal guarantee. Sixteen checks and test #607 pass. Receipt:
`f80cb184c7afeb373ea2ff74f85917385dcaf2cf9377dd54dbf4cbd9c09999d1`.
Evidence: `2d783c67bbc1ae86d925cc7ac803b18423ff3c2174c2e06a2e88b171a348b4e0`.

## Gate 8 result

Gate 8 opens the exact committed targets once for episodes 6, 8, 17, 20, 33, 37,
42, and 47. The conditioned model reaches one-step RMSE `0.0005157450`, beating
persistence (`0.0111420384`), train-only servo (`0.0064470638`), and state-only MLP
(`0.0041211987`) on every held-out episode. It also wins all comparators at horizons
1, 5, 10, and 25; horizon-10 and horizon-25 RMSE are `0.0023277070` and
`0.0042048648`. Empirical simultaneous test coverage is `0.9104010`, with no formal
coverage claim. No raw target artifact or post-open retuning is emitted. Sixteen
checks and test #608 pass. Receipt:
`d1c526ef4eccd426687dd91910011a4939fdc6c0e9bcd47c6448d0ef5b0370ee`.
Evidence: `0c61ef6b224162605d9df12cb7a0f256ff471659416ccecd09b39efef90c09bc`.

## Gate 9 result

Gate 9 exports a 100,708-byte content-addressed package, including the 95,952-byte
selected checkpoint, train normalization, empirical radii, interface manifest, and
blind-evaluation summary. It runs unchanged through the existing
`worldmodel.nonvisual-physical-transition-provider.v1` interface on structured 14-D
state/action input. The provider is inference-only and rejects visual requests,
network access, malformed dimensions, corrupted weights, and authority escalation.
Sixteen checks and test #609 pass. Package receipt:
`5a7ba0d4981ad0d6c401224997af2390f41d71c08208df66d22d3dcaeadec6e9`.
Evidence: `8a213a79af5ef4aa31937adb029f13e5a14e4bae111a81ee480db9cfc05fffe5`.

## Gate 10 result

Gate 10 replays all nine scientific harnesses at 144/144, verifies nine installed
modules, ten CLIs, eight policies, seven package examples, strict Python/native
builds, exact Round 658 predecessor preservation, installed-provider parity, and the
complete 609/609 pre-seal regression. Registered seal test #610 passes. Round 659 is
sealed at 10/10 and 160/160. Seal identity:
`d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e`.

The fixed rubric now records 65% for actual model training and learned validation,
raising overall completion from 94.40% to 96.29%. This does not certify real robots,
hardware-in-the-loop, independent physical safety, arbitrary object dynamics,
cross-task or cross-embodiment generalization, formal independent calibration,
deployment approval, or physical execution authority.
