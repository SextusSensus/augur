# Round 660 — Cross-Task ALOHA Insertion Transfer and Independent Calibration

Status: **sealed — 10/10 gates, 160/160 checks, registered tests #611–620**

Entry score: **96.29%**. Predecessor seal:
`d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e`.

## Why this round

Round 659 proved learned transition accuracy for one external simulated ALOHA cube-
transfer task, but it did not prove cross-task transfer and its empirical uncertainty
radii reused the model-selection calibration role. Round 660 introduces a distinct
peg-insertion task under the same named fourteen-coordinate ALOHA state/action
interface. The Round 659 checkpoint is frozen before any Round 660 target is opened.

The source is `lerobot/aloha_sim_insertion_scripted` at immutable revision
`8ab660912970111cbb26738b11458e6fc4a4aed1`, under MIT. Only three tabular data
Parquet shards and five metadata/card files are downloaded. No image or video file
is permitted.

## Scientific boundary

The task differs, but the robot family, simulator family, dimensionality, initial
pose convention, and publisher-native unspecified coordinate units remain shared.
This round can test cross-task joint-transition transfer and independently calibrated
prediction intervals. It cannot establish cross-robot transfer, object-state
dynamics, real-robot performance, visual understanding, contact-force reasoning,
independent safety, deployment approval, or physical authority.

## Frozen ten gates

1. Verify the immutable publisher revision, MIT license, exact eight structured
   files, predecessor seal, and absence of visual downloads.
2. Audit all three Parquet shards, 50 episodes, 20,000 frames, 19,950 transitions,
   50 Hz timing, named 14-D state/action compatibility, terminal placement, and the
   insertion task label.
3. Hash-rank episodes into four disjoint roles before inference: 10 independent-
   calibration, 20 zero-shot-test, 12 adaptation-train, and 8 adapted-test episodes;
   commit every target separately.
4. Tensorize each role without opening zero-shot or adapted-test targets and bind
   the frozen Round 659 package as the only zero-shot model.
5. Freeze cross-task baselines, one-step and rollout metrics, subgroup metrics,
   interval coverage, no-retuning rules, and conditional-adaptation thresholds.
6. Use only the 10 independent-calibration episodes to compute untouched split-
   conformal coordinate radii for the already-frozen Round 659 model.
7. Open the 20 zero-shot-test episodes once and compare the frozen model against
   persistence, train-only servo, and the frozen state-only ablation at horizons
   1, 5, 10, and 25.
8. If and only if the frozen conditional policy requires it, train on the 12
   adaptation episodes and evaluate once on the disjoint 8 adapted-test episodes;
   otherwise certify that no adaptation occurred.
9. Export a content-addressed task-scope manifest through the existing nonvisual
   transition-provider interface, preserving independent calibration and authority.
10. Replay all evidence, verify clean-install parity and predecessor immutability,
    pass the complete regression, seal Round 660, and update only rubric claims
    supported by the results.

Failure or negative transfer is a valid result. Test targets may not be used to
change architecture, thresholds, split, normalization, or adaptation policy.

## Sealed result

Gates 1–10 pass **160/160 checks** and registered tests **#611–620**. Gate 1 binds the
immutable insertion dataset revision, verifies all eight allowed files
(3,504,835 bytes), confirms the MIT/public/ungated source and ALOHA schema summary,
rejects missing, substituted, or visual files, and performs no split, target opening,
training, hardware dispatch, deployment approval, or physical authorization.

Gate 2 independently reads and audits every structured row across all three shards:
50 episodes, 20,000 frames, 19,950 within-episode transitions, shard row counts
7,200/7,200/5,600, global indices, frame indices, 50 Hz timestamps, 50 terminals,
metadata ranges, and the insertion task registry. Every state/action vector is finite
and 14-D, and both use the exact named motor interface frozen in Round 659. The audit
does not materialize prediction targets or execute inference.

Gate 3 SHA-256-ranks all 50 episodes into pairwise-disjoint roles: 10 independent-
calibration, 20 zero-shot-test, 12 adaptation-train, and 8 adapted-test episodes.
It commits input and target bytes separately for every role. Target values are not
emitted, metrics are not computed, and inference/training do not execute. Because the
dataset is public, this is procedural blinding, not independent evaluator custody.

Gate 4 materializes ten deterministic `.npy` artifacts (4,004,048 bytes) using the
same 42-D causal input and 14-D residual-target semantics as Round 659. Independent-
calibration and adaptation-training targets are materialized; zero-shot-test and
adapted-test targets are forbidden and absent. Every role input commitment is
reverified. The sealed Round 659 package receipt and model SHA-256 are bound as the
only permitted zero-shot model; no normalization fitting, inference, or training runs.

Gate 5 freezes four comparators, native-coordinate RMSE/MAE, per-episode and four
subgroup reports, open-loop rollout horizons 1/5/10/25, acceptance and negative-
transfer thresholds, and all opening counts. Independent calibration treats whole
episodes—not correlated transitions—as exchangeable units: ten episode-path scores,
90% nominal coverage, and order-statistic rank ten. The assumptions are explicit.
Adaptation is forbidden if zero-shot passes; if it fails, exactly one frozen
single-seed fine-tune may use only the 12 adaptation episodes, for at most 380 steps,
with no retry or post-opening hyperparameter change.

Gate 6 opens exactly the ten independent-calibration episodes once and runs only the
frozen model. RMSE is `0.0692573284` and MAE is `0.0345407136`, indicating a large
task shift relative to Round 659. Whole-episode rank-ten coordinate radii and a
simultaneous multiplier of `575.8522291` are computed. The formal 90% path-coverage
statement is explicitly conditional on exchangeability of calibration and future
insertion episodes. Zero-shot and adapted-test targets remain sealed; no training or
retuning occurs.

Gate 7 opens the 20 committed zero-shot episodes once. The conditioned model's
one-step RMSE is `0.0635108194`, versus persistence `0.0105430322`, train-only servo
`0.0064139828`, direct command `0.1380605362`, and frozen state-only
`0.1776567591`. Horizon-10 RMSE is `0.2934583773`, versus persistence
`0.0623984067`. Episode-path simultaneous coverage is 17/20 (`0.85`), satisfying
the diagnostic coverage threshold, but three predictive thresholds fail. Negative
transfer is explicitly recorded and the preregistered rule requires adaptation.
No metric or threshold is changed after opening.

Gate 8 runs exactly one seed for 20 epochs and 380 optimizer steps using only the 12
adaptation episodes. The byte-deterministic 95,712-byte checkpoint reduces training
RMSE from `0.0550198` to `0.00262423`. On the eight once-opened adapted-test episodes,
one-step RMSE is `0.00470093`, versus frozen zero-shot `0.0739162`, persistence
`0.0105164`, and servo `0.00642592`; every preregistered adaptation criterion passes.
Horizon-10 improves from frozen `0.341292` to `0.0850560`, but remains worse than
persistence `0.0619368`. That limitation is retained explicitly. There is no retry,
normalization refit, architecture change, raw target artifact, or retuning.

Gate 9 exports a deterministic, relocatable 103,032-byte package through
`worldmodel.nonvisual-physical-transition-provider.v1`. Its scope is exact: ALOHA,
the pinned insertion task/revision, native unspecified coordinates, and fourteen named
motors. Wrong-task, wrong-dimension, visual, corrupted-model, network, and authority-
escalation requests fail closed. The package includes independent episode-path radii
but makes no formal coverage claim for an arbitrary request. It remains proposal-only.

Gate 10 replays all nine scientific harnesses for 144/144 focused checks, verifies
byte-exact clean-install parity for nine Python modules, ten CLIs, six policies, and
eight package/example files, preserves the Round 659 predecessor seal, passes strict
Python and warning-as-error native builds, and binds the complete 619/619 pre-seal
regression. Registered seal test #620 passes. Round 660 is sealed at 10/10 gates and
160/160 checks with evidence identity
`0a97273f849d883b6b174f2b87e3ed48874480423a8f481c11a6ea4b480b4984`.
The evidence raises actual learned training/validation from 65% to 75% and overall
completion from 96.29% to 96.59% (public shorthand 97%). It does not establish
cross-robot transfer, real-hardware performance, independent physical safety,
deployment approval, or reliable long-horizon superiority over persistence.

Evidence: `data/round-660-external-insertion-source-evidence.json`, identity
`fd93eee88594539391607293078cc102621a8f8367ea687ada4d6d48986a3ee0`.
Gate 2 evidence: `data/round-660-external-insertion-trajectory-audit-evidence.json`,
identity `f9bba06338a946a3847b3330c87e184368f6b5ddb116f54def3d7815fc454531`.
Gate 3 evidence: `data/round-660-external-insertion-role-commitment-evidence.json`,
identity `354143d828d59bd01361ec28777ac5d9c3845ca15c0587629c5ffd0925d47dc1`.
Gate 4 evidence: `data/round-660-external-insertion-tensorization-evidence.json`,
identity `22681391e9b699e200620300a0283c83a26346078db00861c383dce9039f57bb`.
Gate 5 evidence: `data/round-660-cross-task-evaluation-preregistration-evidence.json`,
identity `03b565ed740926f313f8e18e734313ccec5c2fe67991fec835d865d7a24953fc`.
Gate 6 evidence: `data/round-660-episode-block-conformal-calibration-evidence.json`,
identity `f76cb49ed14a8a29cfead62f26613b464b6c553a0e9f14c610d2749192a5cb02`.
Gate 7 evidence: `data/round-660-cross-task-zero-shot-evaluation-evidence.json`,
identity `4bc1fc443f7f40d4a0bfd0dae4ef14503b59ee5be6a42d0054c0963977142414`.
Gate 8 evidence: `data/round-660-conditional-adaptation-evaluation-evidence.json`,
identity `dcf506f5f1024a435c433dd17c36093e359159be4b3c7afd9a33b089ed99e433`.
Gate 9 evidence: `data/round-660-adapted-aloha-insertion-provider-evidence.json`,
identity `deb299c64bd25f9049b159adc88b19ca902360bac990dc7fa18278e5987d36ca`.
Gate 10 evidence: `data/round-660-packaging-regression-seal-evidence.json`, identity
`0a97273f849d883b6b174f2b87e3ed48874480423a8f481c11a6ea4b480b4984`.
