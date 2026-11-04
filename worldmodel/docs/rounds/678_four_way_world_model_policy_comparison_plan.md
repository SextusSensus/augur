# Round 678 four-way world-model and policy comparison plan

Status: preregistration draft frozen before TD-MPC2 adaptation, training, provider execution, or new outcome collection.  
Entry completion: **97.34%**.  
Percentage awarded: **0.00%**.

## Scientific question

Under the same structured observation, action semantics, development episodes, candidate actions, and protected outcomes, does the Round 676 action-causal world model make better physical decisions than:

1. an independently implemented latent world-model planner (TD-MPC2);
2. a task-specific learned policy; and
3. a persistence or analytic controller?

This round compares decision systems. It does not treat TD-MPC2 as a replacement for our model, and it does not allow any participant to control hardware.

## Frozen systems

### Our model

The accepted Round 676 three-member ranked ensemble is the primary system. Its weights, normalization, candidate construction, and decision rule remain frozen. Retraining or selecting a different checkpoint is forbidden.

### TD-MPC2

The upstream implementation is pinned to official repository commit `e9f59321933cbc8e11a002b842adc7d4ffae8ff1`, tree `6c20d5b0327d939ce99561184b645d9ddfae1d9e`, under the MIT license. The source is preserved at `data/external-cache/tdmpc2-e9f5932`.

TD-MPC2 supports state observations and continuous actions. Its upstream default planner uses horizon 3, 512 samples, 64 elites, 24 policy trajectories, and 6 iterations. Those defaults are recorded but are not automatically fair against a fixed-candidate ranker.

The primary comparison therefore asks each learned system to score the same frozen candidate action set. A secondary native-controller analysis may allow TD-MPC2 to propose continuous actions, but it must report wall time, model calls, candidates evaluated, horizon, and memory separately and cannot replace the equal-candidate result.

No pretrained TD-MPC2 checkpoint is eligible for the primary comparison because available checkpoints were trained on different tasks and potentially additional data. The adapter will use the pinned architecture initialized from a preregistered seed and trained only on the same development roles available to the other trainable systems.

### Task-specific policy

Use the frozen Round 676 task specialists for PickCube-v1, PushCube-v1, and PegInsertionSide-v1. Each specialist may act only on its declared task. A specialist never receives another task's data or protected outcomes.

### Persistence or analytic controller

Use the frozen nonlearned task baseline already present in candidate construction: persistence when no qualified physical transition is available and the frozen analytic proposal where available. It has no fitted test-time parameters.

## Two comparison tracks

The adapter contract is frozen separately in `specs/round678_equal_information_adapter_contract.json`.

### Track A — equal-candidate decision ranking (primary)

All four systems receive:

- the same structured state/history and masks;
- the same task and embodiment identifiers;
- the same ordered candidate actions;
- the same candidate count and action bounds;
- no image, video, language, protected reward, or future state; and
- one deterministic inference seed where stochasticity exists.

Each returns one score per candidate, a selected candidate identity, uncertainty or confidence if natively available, runtime measurements, and an abstention state. Unsupported scoring must fail closed rather than being approximated silently.

This is a prospective test. Round 676's matched-action metric scored a candidate by comparing its predicted transition with the already observed next state. That remains valid retrospective action-causal evidence, but it cannot be used as the decision rule here because the next observation is unavailable before acting. In Round 678, our model instead predicts each candidate's successor state and applies a task utility frozen from development data only.

The “task-specific policy” comparator is a fresh behavior-cloning policy for each task. The existing Round 676 specialists are task-specific dynamics models, not policies, and will not be relabeled.

### Track B — native policy/controller behavior (secondary)

Each system may use its native action-generation procedure. Compute is not forced equal, but every planning and inference resource is measured. Track B answers a product-efficiency question and cannot be used to overwrite Track A.

## Fairness and leakage controls

- Development-training, development-calibration, and protected episodes are disjoint by whole episode.
- All TD-MPC2 adaptation choices are frozen before any Round 678 protected outcome exists or opens.
- Round 676 protected outcomes are already known and are ineligible as Round 678 protected evidence.
- Round 676 data may be used only according to its existing role; known protected outcomes may not enter training, tuning, debugging, normalization, reward construction, or checkpoint selection.
- No participant receives images or language in the primary nonvisual comparison.
- Missing fields, unsupported tasks, nonfinite outputs, timeouts, and adapter failures count as abstentions or failures under a frozen rule.
- One terminal checkpoint per trainable provider is selected before protected evaluation; best-test checkpoint selection is forbidden.
- Hyperparameter retries after any protected open are forbidden.

## Budget matching

Track A fixes the candidate population and rollout horizon. The report must additionally show:

- trainable parameter count;
- optimizer steps and examples consumed;
- training accelerator time and peak memory;
- inference wall time and peak memory;
- learned transition/value calls per decision; and
- candidate-state evaluations per decision.

Parameter count is reported, not artificially equalized. A sensitivity analysis may train a smaller TD-MPC2 configuration chosen before protected collection. It is a separate registered system, not a replacement selected after results.

## Outcomes and metrics

Primary metrics:

- action-selection accuracy against the protected candidate outcome ordering;
- mean true selected-action advantage;
- success or task reward when externally available;
- Wilson lower confidence bound for discrete selection accuracy;
- abstention, invalid-output, and timeout rates; and
- paired per-episode differences with a multiplicity-aware decision rule.

Secondary metrics:

- one-step and multi-step structured-state prediction error;
- calibration/coverage where a system emits uncertainty;
- safety-supervisor rejection rate;
- latency, throughput, memory, and energy where measurable; and
- performance per model call and per millisecond.

The comparison will report all four systems whether our model wins or loses.

## Protected evidence requirement

Round 678 needs a new outcome set that did not exist when this preregistration was frozen. Eligible sources are:

- a fresh simulator campaign collected under new custody for scientific comparison; and
- separately, the future Round 677 real-robot or exact-controller HIL campaign for product evidence.

A fresh simulator result can strengthen model comparison but earns no automatic hardware, independent-safety, or product percentage. Only authentic external robot/HIL evidence can close those product gaps.

## Authority boundary

This plan authorizes source audit and adapter implementation only after their individual preflights. It authorizes no training, protected opening, hardware dispatch, deployment, or physical execution.

## Preregistration audit

The first independent audit passed 25 of 26 checks but rejected a claim-boundary wording mismatch. That failed attempt is preserved under evidence ID `9d69c2a70229da106451917d6c82c91016115cfd92e40bb66ae86995c2d6cc76`; it was not deleted or rewritten.

After changing only the audited literal to match the preregistered real-robot or exact-controller HIL boundary, the audit passed 26 of 26 checks. The accepted evidence ID is `316eeef2138273b75998c39898366469d73ed874bc9f5f086ad723839e9f4e42`.

This audit authorizes the source and protocol record only. The TD-MPC2 adapter, training, protected evaluation, and hardware execution remain unauthorized.

## Equal-information contract audit

The prospective adapter contract passed 26 of 26 checks before implementation. Its specification SHA-256 is `003f041e9de7dc5e7ed57f4fa6cb04b996c3a63b16c50889c4d742a63523d984`, and its audit evidence ID is `32e3a798dbecac7cf2a33a17d822af66ea244cc3b62542f1a5c7e389d6b9cadc`.

The next gate is implementation plus zero-step testing of all four provider interfaces. That gate may not create an optimizer, train a model, read protected outcomes, dispatch hardware, or authorize deployment.

## What the comparison has already taught us

These are design findings established while making the comparison valid; they are not performance results.

1. **Dynamics prediction is not yet decision competence.** Round 676 proved that the model can discriminate actions retrospectively when the observed next state is available. A deployed robot must choose before that next state exists. The product therefore needs an explicit prospective bridge: candidate action → predicted successor state → task utility → selection or abstention.
2. **A world model and a policy answer different questions.** The world model predicts consequences; a policy directly proposes an action. Comparing both shows whether explicit physical prediction adds value beyond imitation on the same demonstrations.
3. **TD-MPC2 is a model-based control system, not merely another dynamics network.** Its learned latent dynamics, reward, value, and planner are coupled. Track A isolates candidate-ranking quality under equal information; Track B separately measures the benefit and computational cost of its native planner.
4. **The analytic controller is scientifically essential.** If a simple geometric or persistence rule performs equally well, a learned system has not yet justified its complexity. It also supplies a fail-closed fallback when learned providers abstain.
5. **Comparator names must describe actual mechanisms.** Round 676 task specialists are task-specific dynamics models, not policies. The policy comparator must therefore be trained as a real task-specific behavior-cloning policy.
6. **Fairness requires equal information, not equal architecture.** All providers receive the same current structured state, task and embodiment identity, previous action, and ordered candidates. Parameter count and compute are measured rather than artificially forced to match.
7. **The evaluation must be prospective and newly protected.** Known Round 676 outcomes cannot establish the Round 678 result. Candidate choices must be frozen before one fresh outcome opening.
8. **Success has several meanings.** The experiment must report task performance, robustness and abstention, latency and memory, sample/training cost, and model calls. One aggregate score would hide product-relevant tradeoffs.
9. **Simulator evidence cannot close the robotics product claim.** Even a decisive simulator win does not establish sensor robustness, controller timing, safety integration, or real contact behavior. Authentic external robot or exact-controller HIL evidence remains necessary.

## Questions the executed comparison will answer

- Does our structured physical world model choose better actions than direct task-specific imitation?
- Does it outperform a nonlearned analytic/persistence controller strongly enough to justify learning?
- Does TD-MPC2's value-learning approach outperform explicit predicted-state task utility under identical candidate information?
- Which system degrades most safely through abstention rather than confidently selecting a bad action?
- Which advantage survives when measured per parameter, training example, model call, millisecond, and unit of memory?
- Does native TD-MPC2 planning improve over its equal-candidate Track A result enough to justify the additional compute?

No answer to those six questions may be claimed until the fresh protected comparison is executed.

## Shared provider-interface preflight

The common request/result layer is implemented in `src/round678_comparison_providers.py`. It validates the exact structured-state, graph, task, embodiment, previous-action, and eight-candidate shapes; records inference time and computational counts; and converts nonfinite outputs or non-unique maxima into explicit abstentions.

The synthetic zero-step preflight passed 18 of 18 checks with evidence ID `aa1f09ea47ed78f423d24598260304d0388c7bd8551c35e9297cc006e0e199be`. It exercised all four provider mechanisms, malformed-input rejection, nonfinite-output rejection, tie abstention, fallback reporting, and accounting fields.

This does not prove that a real checkpoint adapter works. No optimizer was created, no training ran, no checkpoint loaded, no protected artifact opened, and no hardware action was dispatched. The next scientific gate is to freeze the prospective task-utility equations and then connect real frozen/checkpoint-backed adapters.

## Prospective task utility and geometry finding

The utilities were derived from the exact ManiSkill source commit `a4a4f9272ad64b1564035874b605ceb687b63ed8`, not from protected outcomes. PickCube uses object-to-goal distance plus the source task's Panda arm-static condition. PushCube uses planar goal distance plus the source task's on-table height condition. PegInsertion transforms the predicted peg-head anchor into the current hole frame and measures the exact longitudinal and lateral insertion conditions.

This audit exposed a genuine state-representation gap. The Round 676 `4 × 31` state contains actor poses and velocities but does not contain PegInsertion's randomized peg half-length, peg radius, hole-center offset, or hole radius. Box-center distance is not an exact substitute. The common request therefore now includes a six-value masked task-geometry context, supplied identically to all systems from reset metadata in simulation or calibrated scene estimation on hardware.

The amended equal-information contract passed 28 of 28 checks with evidence ID `a62b37262ebef741d0432bfda6fa3d849ed0776acf640582920f6cd40d27e21b`. The previous contract evidence remains recorded as superseded rather than erased.

The task-utility implementation passed 13 of 13 zero-step checks with evidence ID `28b8e86d69412bbdcf03991872bb74db30e6db2b16a563b3cf57dcce185c5b69`. Verified properties include finite task scores, monotonic goal progress for PickCube and PushCube, quaternion-sign invariance, rejection of zero-norm quaternions, member equivariance, and absence of observed-successor, reward, success, protected-data, training, and hardware access.

The utility is a task-progress function, not a safety certificate. Real adapter execution, optimizer creation, training, protected collection, and hardware dispatch remain closed.

## Real frozen Round 676 adapter preflight

The first real checkpoint-backed provider is implemented in `src/round678_round676_adapter.py`. It verifies the existing Round 676 evaluation custody, loads only the three accepted ranked terminal checkpoints, applies the original train-only normalization, predicts one structured successor for every candidate and member, and passes those successors to the frozen prospective utility.

The CPU preflight used one declared `development_train` state and eight development actions as inference probes. It passed 12 of 12 checks with evidence ID `cc0f977fa3bc4ac534f2a6207e6ba86375353a8b7e2a1315ca666fa8b5096857`. The three-member ensemble returned finite scores and selected candidate index 4. Parameters were unchanged, no optimizer existed, and no calibration, protected, or hardware source was accessed.

This establishes adapter executability, not comparative superiority. The selected probe action has no protected outcome and is not reported as correct. At this stage, TD-MPC2 and task-policy training remained closed.

## TD-MPC2 and task-policy architecture preflight

The learned baselines share one exact 341-value observation encoding: 124 masked state values, 124 node-mask values, 72 relational edge values, six task-geometry values, six geometry-mask values, eight previous-action values, and one embodiment indicator. TD-MPC2 receives task identity through its upstream learned task embedding; the policy baseline dispatches to one independent policy per task.

The adapter imports the real pinned `common.world_model.WorldModel` class at commit `e9f59321933cbc8e11a002b842adc7d4ffae8ff1`. Its registered 5M configuration contains 5,329,710 trainable parameters for this input. Candidate scoring decodes and averages all five Q-network outputs over the exact eight supplied actions. Native MPPI planning remains outside primary Track A.

The three behavior-cloning policies each use `341 → 256 → 256 → 8` with LayerNorm, SiLU, and bounded Tanh output. Together they contain 469,272 trainable parameters, close to the 498,624 parameters of our single shared physical world model.

The first preflight passed 18 of 19 checks but exposed an arithmetic-only policy parameter inventory error: 466,968 had been declared instead of the measured 469,272. Its failed evidence ID `6c8a47c7d6adf5eff27cd7e90779e98e80a2e7c1ffd8a5072a35040b34849926` is preserved. After correcting only that inventory value, the preflight passed 19 of 19 checks with evidence ID `bf82b3d25395363e2447ef02d905a239b76b22d5d33c4ff30c5dabab250d61b5`.

Fresh TD-MPC2 abstained at zero-step because the upstream implementation deliberately zero-initializes the final Q layers, so all candidate values tie before training. This is expected fail-closed behavior and is not comparative evidence. No optimizer, backward pass, parameter update, protected access, or hardware dispatch occurred.

## Development geometry reconstruction

The historical PegInsertion demonstrations contain episode reset seeds but not the randomized peg and hole geometry in the `4 × 31` tensor. ManiSkill 3.0.1 was installed and each development-training insertion episode was reset under its recorded seed. The extracted six-value geometry contains peg half-length, peg radius, hole-local y/z offset, hole radius, and the source task's insertion x bound.

The materialized artifact covers exactly 120 development-training episodes: 40 per task. For PickCube and PushCube it records the source task constants; for PegInsertion it records per-episode geometry. All 40 replayed peg and box initial poses matched the recorded HDF5 actor poses with maximum absolute error exactly `0.0`.

Independent verification passed 11 of 11 checks with evidence ID `44055fba4d9ee50456d2b5469efafa2bf69cf1aa3efae4a45433a88a2ee232c4`. The artifact SHA-256 is `c035fd5abe13737262350c7e7aba09c18bd28f6cafa210abb756976e964d0094`; its manifest ID is `4a2c5bbf605e00d9caac6d6ef5e4f6fa129db565e958351c0784a7f358a71f55`. No outcome field is retained, and no calibration or protected episode is included.

This makes development-only TD-MPC2 utility-target construction possible. It does not authorize optimizer creation or training.

## Development training tensors and action coordinates

The absolute Panda `pd_joint_pos` commands are not naturally bounded to `[-1,1]`; observed development coordinates span approximately `-2.61` to `2.93`. TD-MPC2 and the Tanh policy therefore use a per-task affine action transform fitted only on development-training actions. Variable coordinates map to `[-1,1]`. Constant coordinates are explicitly masked, normalized to zero, and decoded to their empirical native center. PushCube's gripper coordinate is one such constant at native value `-1`.

The first materialization attempt failed before output because exact Python float equality rejected the float32 insertion bound. The second failed before output because the initial contract incorrectly forbade constant action coordinates. Both incidents are preserved. The corrected materialization contains 11,790 current and next 341-value observations, normalized observations, native and normalized actions, analytic utility targets, episode identities, and normalization/action-transform statistics.

Independent verification passed 15 of 15 checks with evidence ID `71ff130f65848c62c6995b38a771cdd7b8cfdf0775fcdb6197d16b67d701ec86`. It verified episode lineage, zero previous action at all 120 episode starts, no cross-episode history, exact next-history construction, action round-trip error at most `1.1920928955078125e-07`, bounded normalized actions, unchanged mask blocks, and full utility recomputation error at most `1.9045397365857752e-06`. The tensor artifact SHA-256 is `7149889279473391875f1c1e909ebaa3be03a05931ac626ebea40e69927d73c3`.

The task-utility preflight was also strengthened to bind both its implementation and specification hashes. The current 13-of-13 evidence ID is `d881bc65ac900ee4576ec46f03c368d0370c19fdcde2e2070b392c83ba438816`; the older unbound evidence remains recorded as superseded.

## Frozen baseline training campaign

TD-MPC2 receives one fresh 5M-model run with seed `678401`, 6,000 optimizer steps, batch size 256, sequence horizon three, upstream loss coefficients, and the upstream separate policy update. The task-policy comparator receives one independent 3,000-step run per task with seeds `678501` through `678503`, batch size 256, and normalized-action MSE.

Training compute is intentionally not claimed equal. Every system uses the same development roles, while parameters, examples, accelerator time, memory, and checkpoint bytes are reported explicitly. Only terminal checkpoints are eligible; best-loss or test-selected checkpoints and post-protected retries are forbidden.

The campaign contract passed 18 of 18 checks with evidence ID `5826aae0eb007a7b4b2f799ae80537eaaaede7f1877c34417cbda8793adb47da`. This authorizes runner implementation and zero-step runner testing only. Optimizer creation and training remain unauthorized.

## Executable self-service training runner

The development sampler and losses are implemented in `src/round678_baseline_training.py`. There are 10,710 eligible horizon-three TD-MPC2 sequence starts. Every eligible window was verified to remain inside one episode with consecutive step indices and no preterminal crossing.

The first runner preflight reached its backward checks but failed during checkpoint verification because TD-MPC2's TensorDict state contains both tensors and metadata such as `torch.Size`. That failed attempt is preserved. A type-aware exact comparison repaired only the verifier. A later reproducibility audit also bound PyTorch's stochastic policy-sampling seed; two independent preflight executions then produced the identical evidence ID.

The stable runner preflight passed 15 of 15 checks with evidence ID `2d20cbde453cbea97b33370ef8792dd08ea15f0071ae185ee8835b050da52135`. Finite gradients reached the TD-MPC2 encoder, dynamics, reward head, five-Q ensemble, task embedding, and policy prior, as well as every task-specific policy. Parameters remained unchanged because no optimizer or step existed in the preflight.

`train_round678_baseline_run.py` is the executable self-service runner. It supports the four frozen run IDs, deterministic development sampling, exact step limits, terminal-only checkpoints, resource accounting, zero retry, and CUDA-without-silent-CPU-fallback behavior. Before optimizer construction it requires a one-use authorization bound to the exact campaign, runner, preflight evidence, tensor artifact, run ID, and maximum step count.

The original executable runner audit passed 12 of 12 checks with evidence ID `251a73e988791389cbd0623d0919a390f54561990771393824b2d48fc2be004f`. A later completion-verifier audit found that the runner retained only its terminal metric row. That was sufficient to bind the claimed checkpoint step but insufficient to independently inspect every optimization step. Before any training authorization, the runner was strengthened to write a content-addressed `training-metrics.json` containing every step in order.

The resealed runner SHA-256 is `14e20a17821337d8299b8a3df791ba5d24dd70b121e764d1f3feec23014f8ea5`. Its current audit passes 13 of 13 checks with evidence ID `53bb0f71cedc54a0edf06c66b97384950608b690395232694584efde043e2fc6`; the earlier 12-check evidence remains preserved as superseded. The included authorization template has `authorized: false`, is bound to the new runner hash, and was proven to refuse execution. No run output directory exists; training has not started.

## Independent training-completion gate

`src/round678_training_completion.py` verifies the four terminal run packages before any checkpoint becomes eligible for protected comparison. For each frozen run it validates the exact authorization bytes, campaign and runner hashes, seed, optimizer-step limit, training tensor, result identity, checkpoint path and bytes, full metric-trace path and bytes, resource accounting, and forbidden-access flags. It requires metric rows numbered continuously from one through the exact frozen limit, finite values in the exact run-specific schema, and a terminal metric identical to the last trace row.

The verifier then loads every checkpoint strictly into the pinned TD-MPC2 or task-policy architecture, rejects nonfinite tensors and unsupported metadata, computes parameter-content hashes, and requires all four terminal parameter artifacts to be unique. It emits one campaign completion identity but makes no capability claim.

The synthetic preflight created four initialized architecture-compatible checkpoints without optimizers or training and passed 15 of 15 checks twice. The verifier was then strengthened to place its own implementation hash and explicit pass status inside every completion manifest. Its current evidence ID is `07090b09a8f2b1c84c0b9e6cecc033672d2080fc1f0227e678f23ec04b43702f`, and implementation SHA-256 is `2691157e63f6123e0daf4756044771893f16ad03f10ee225eb9726441ca90cca`. The earlier evidence ID `fdc4de95c2dafce9d1363442953f92768f9ed6c8ba9c3bf09be3feb96ff28e39` remains preserved as superseded. Adversarial probes verify rejection of wrong optimizer steps, false authorization, incorrect example accounting, discontinuous metric traces, protected-data access, checkpoint architecture mutation, and incomplete run packages.

These initialized checkpoints are synthetic verifier fixtures and are deleted with the temporary preflight directory. They are not trained artifacts. Real run output count remains zero and overall evidence-gated progress remains 97.34%.

## Completion-bound four-provider bundle

`src/round678_trained_provider_bundle.py` closes the bridge from verified terminal artifacts to protected choice generation. It accepts only a completion manifest whose identity, verifier implementation hash, four-run inventory, strict-load verdict, authorization verdict, resource-accounting verdict, zero-retry status, and zero-protected-access status are intact. It independently rechecks checkpoint byte hashes, seeds, step counts, campaign and training-tensor identities, task ownership, parameter commitments, and uniqueness before exposing a provider.

The learned baselines now use the exact development-only coordinates used during training. TD-MPC2 receives normalized 341-value observations and per-task normalized candidate actions. Each task-specific policy emits normalized actions, which are compared against candidates in that same normalized coordinate system and can also be decoded to native controller commands. Constant controller coordinates are restored to their frozen native centers and any candidate that mutates such a coordinate is rejected. The persistence baseline also computes distance in the corresponding per-task normalized action coordinates.

The bundle exposes exactly `our_model`, `tdmpc2`, `task_specific_policy`, and `persistence_or_analytic_controller`. The Round 676 ensemble remains frozen and supplies prospective successor predictions to the task utility; no known outcome enters any provider. The initialized TD-MPC2 fixture abstains because its zero-initialized Q heads tie, demonstrating the intended fail-closed path rather than performance.

The bundle preflight exercised all four providers on development-only inputs from all three tasks. It was strengthened to require explicit artifact commitments for every provider: the three Round 676 ensemble checkpoints plus adapter and utility code, the TD-MPC2 terminal checkpoint, the correct terminal policy checkpoint for each task, and the frozen persistence implementation. The current preflight passes 17 of 17 checks with evidence ID `848b17187b30eb4e9badc7bf432ffad359271c4b277465bd6e75b37857ae9372`; the earlier 16-check evidence ID `41bc743f61ecf74aa20f91b6c053bb5e0a2069083fbb2c96cffc850129afd311` is preserved as superseded. It also verifies exact normalization, score shapes, model-call accounting, native constant-coordinate preservation, parameter immutability, and rejection of false completion, altered parameter commitments, out-of-range actions, and constant-coordinate mutation. The current bundle implementation SHA-256 is `b89438a4a932c2871bd8c57c04b27f9d5cc8aefd2e1d3e511be6567e4cc95faa`.

All baseline checkpoints used by that preflight were initialized synthetic fixtures in a temporary directory, not trained outputs. Training, protected choice generation, outcome access, and hardware dispatch remain zero, so overall progress remains 97.34%.

## Authorized outcome-blind choice runner

`run_round678_four_system_choice_freeze.py` is the executable bridge from fresh input custody to the protected choice freeze. It first validates all fresh request bytes and derives the zero-open custody identity. It then requires a one-use authorization bound to the exact runner, provider bundle, completed training campaign, input manifest, input custody, and episode count. The authorization explicitly forbids protected outcome opening, hardware dispatch, and retries.

The consumption receipt is written with exclusive-file semantics before the provider bundle is loaded or any provider executes. Every provider then runs exactly once for every episode. Each choice records its request hash, exact provider-artifact commitment, candidate-score byte commitment, selected candidate or explicit abstention, inference latency, model calls, and candidate-state evaluations. The runner refuses altered provider order, incomplete artifact inventories, or a mismatched execution budget, and writes the 360-row choice artifact plus its canonical freeze identity. A failed run preserves its consumed receipt and output directory; rerun is not silently permitted.

The synthetic preflight validated 90 outcome-free request artifacts and exactly 360 provider executions. It passed 21 of 21 checks twice with stable evidence ID `aebbf6a94299ff020f78bc6cb8719f27a944c6d19335b95453e12c0eb2fd37b5`. Static inspection proves authorization consumption precedes provider-bundle construction and that the runner contains no optimizer, backward pass, training step, opened-outcome evaluator, or hardware path. The runner SHA-256 is `b9db21dc0f6a0993d30439933c019f2708e6451d7f8fa3bb5b35eb9e84cedcba`.

The public choice-authorization template remains `authorized: false`. The 360 preflight choices came from deterministic fake providers and carry no performance meaning. Real provider execution, real choice-freeze count, protected-open count, and hardware dispatch all remain zero; overall progress remains 97.34%.

## Protected comparison campaign contract

The post-training comparison lifecycle is now frozen in `specs/round678_protected_comparison_campaign.json`. Its required order is: verify all terminal training checkpoints, commit a genuinely fresh source reservation, collect current-state inputs while candidate outcomes remain hidden, materialize the same ordered eight candidates for every provider, freeze all four systems' choices, consume one authorization, open candidate outcomes once, and report every system even if one fails.

The campaign requires at least 30 fresh episodes per task (90 total), zero overlap with Round 676 episodes, recorded simulator revision and reset identity, request and checkpoint lineage, candidate-score commitments, explicit abstentions, and resource accounting. It forbids a single aggregate winner score because scientific and product tradeoffs must remain visible per task, per metric, and per resource cost.

The contract audit passed 18 of 18 checks with evidence ID `ae2f70383dc289bb68d4978978893e9cf3557589c8d4293b19dbfb3ea856957a`. Its campaign SHA-256 is `a7d14487728aa8cb31ea4cfcffccf73dd2fb664bc18b1d48f424ac57d2578007`. The earlier audit ID `c182123717dbb3b6ee1542ca573a364b08ab5ecd141318775f9bf09fd9c9d8be` is superseded because the false authorization template was strengthened to bind the sealed evaluator and verified input custody. The authorization template remains deliberately false and incomplete. No fresh source was reserved or collected, no choice was executed, no protected outcome was opened, and no training began.

This closes the design ambiguity around what happens after training, but it does not add product evidence. The evidence-gated overall score remains 97.34%. The next causal dependency is operator-authorized execution of the four frozen training runs; fresh protected collection cannot validly move ahead of verified terminal checkpoints.

## Executable input custody and choice freeze

`src/round678_protected_comparison_custody.py` now implements two outcome-blind operations. The first validates a fresh input package, checks at least 30 episodes for each task, verifies every request artifact byte-for-byte, enforces the common structured-state and task-geometry shapes, commits source revision and reset identities, and recursively rejects protected outcome fields. The second freezes exactly one selection or explicit abstention for every combination of episode and the four canonical provider IDs.

Each frozen choice binds the input request, provider artifact, candidate-score commitment, selection or abstention, latency, model calls, and candidate-state evaluations. The freeze is refused unless all four providers cover every episode, the input custody has zero outcome opens, and no duplicate, missing, malformed, or lineage-mismatched record exists. Choice ordering is canonical, so an equivalent submission produces the same freeze identity regardless of input row order.

The synthetic adversarial preflight passed 15 of 15 checks with evidence ID `3f271dcd6cfa992be09980287ab0e0e0b092af02fc522abbe5c62811600bc1cd`. It exercised 90 outcome-free synthetic requests and 360 synthetic choice records, then proved rejection of embedded outcomes, Round 676 overlap, request-hash mutation, inadequate episode count, missing or duplicate choices, request-lineage mutation, invalid candidate indices, and previously opened custody. The implementation SHA-256 is `96ea6a522442942c9694d0789e435d461220fee617223ec7d110226e6c7be219`.

This is infrastructure evidence only. The synthetic choices were not produced by the four models, no real Round 678 source exists, no protected outcome was read, and no comparative conclusion follows. Training output count, real source count, real choice-freeze count, and protected-open count all remain zero; overall progress remains 97.34%.

## One-open authorization and independent evaluator

`src/round678_protected_comparison_evaluation.py` adds the final protected-analysis mechanics. A one-use authorization must bind the exact campaign, evaluator implementation, fresh input custody, four-system choice freeze, and independently held outcome custody. The receipt is created with exclusive-file semantics before the caller may read any outcome bytes; a second consumption attempt is refused.

After opening, the pure evaluator verifies the receipt, recomputes the frozen choice commitment, checks exact episode and request lineage, and requires eight finite candidate utilities for every episode. It reports every provider both pooled and per task: action-selection accuracy, conditional non-abstaining accuracy, selected-action advantage, Wilson lower bound, abstention, invalid-output and timeout rates, latency, model calls, and candidate-state evaluations. It also reports all six pairwise episode-level comparisons and deliberately produces no single aggregate winner score.

The first synthetic preflight passed 16 of 17 checks because its mutation probe replaced an existing candidate index `0` with `0`; that failed evidence is preserved as `protected-comparison-evaluator-preflight-attempt-1.json`. Correcting only the probe to guarantee a different index produced 17 of 17 passing checks. After adding independent outcome-custody validation and removing a circular byte commitment, the current evaluator preflight remains 17 of 17 with evidence ID `7f0b1a28882f2e6ed5b5e01581b595b6a7a4c5c97fa02f8eab5a1ec7e360e43b`; evidence `469ceaa031332fe9ba8d4871f397842354eef594c41389aa578a1990e2e0289e` is superseded. The current evaluator implementation SHA-256 is `9b0c7b1535df7b5eef0f84068d3a2b4f9a9e683dd0929301dcef6d2c72a1d146`.

The adversarial checks prove refusal of false or incorrectly bound authorization, double consumption, post-freeze choice mutation, incomplete outcomes, altered outcome lineage, nonfinite utilities, and incorrect receipts. They use only synthetic data. No real authorization was consumed and the real protected-open count remains zero.

## Independent outcome custody and one-open runner

`run_round678_protected_comparison_once.py` connects the frozen choices to the protected evaluator. Before opening anything, it revalidates the fresh input package and custody identity, verifies the canonical choice freeze, and validates a separate outcome-custody record. That record binds the input custody, choice freeze, episode count, artifact path, exact outcome-byte SHA-256, independent custodian identity, zero open count, and zero-retry rule.

An initial fixture design exposed a circular commitment: embedding the custody ID inside outcome bytes while deriving that custody ID from the outcome-byte hash has no stable general solution. The corrected design is acyclic. Outcome bytes contain only episode outcomes; the custody record commits their hash; the one-use authorization and consumption receipt commit the custody ID. The evaluator result carries that receipt-bound custody ID.

The executable creates its exclusive output directory and consumes authorization before its sole outcome-read call. It then reads the committed bytes exactly once, rejects any hash mutation, evaluates all 90 episodes and 360 frozen choices, reports all four systems and all six paired comparisons, and writes one content-addressed result. Static inspection verifies exactly one outcome-read call and proves the receipt precedes it.

The synthetic end-to-end preflight passes 16 of 16 checks twice with stable evidence ID `d0f7b7a102d94996cce06ba2f6b6b059d0aab9bfe1991b3962eb16627cf4b870`. It rejects false authorization, postcommit outcome mutation, and already-open custody; verifies the 90-episode result, all four system reports, six pairwise comparisons, one-open zero-retry state, and absence of an aggregate winner. The runner SHA-256 is `773c4b5f49c1c78638d6129a148e3af743dc6251dd690ea36a01709fa3c4dbac`.

Both authorization and custody public templates remain fail-closed. All outcomes in the preflight were temporary synthetic values. The real protected-open count remains zero, so no comparison conclusion or progress credit follows; overall progress remains 97.34%.

## Independent in-memory result verification

The evaluator now reports `selected_success_observation_count` and `selected_task_success_rate_when_available` for every provider, pooled and per task. This closes the preregistered task-success reporting requirement without treating missing success labels as failures or inventing labels from utility values.

`src/round678_protected_result_verifier.py` is a separate implementation of the protected analysis. It does not call the evaluator. From the already-open in-memory outcomes, it independently reconstructs every episode decision, strict-best correctness value, selected-action advantage, optional selected success, pooled and per-task summary, Wilson lower bound, abstention and failure rate, resource mean, and all six paired differences. It then reconstructs the entire expected protected result and compares both content and canonical identity.

This verifier runs inside the sole-open executable immediately after evaluation, so independent verification adds zero outcome-file reads. The runner writes both the protected result and its verification evidence, and refuses acceptance if any verification check fails.

After this integration, the one-open end-to-end preflight passes 19 of 19 checks twice with stable evidence ID `284790cae85217123d8c6812cf694aacf1509274f6f35d9e3a6354ac296fe1c4`. It deliberately changed our model's reported pooled accuracy, recomputed the tampered result identity, and still rejected the report because independently derived metrics differed. The prior 16-check runner evidence `d0f7b7a102d94996cce06ba2f6b6b059d0aab9bfe1991b3962eb16627cf4b870` is preserved as superseded. The current runner SHA-256 is `5f2c9e6a2728401242b3d2e5ffaac809381ca589cf959e268cec8f20bb9fbec9`.

The updated evaluator preflight remains 17 of 17 with evidence ID `c878eaf87986a6bb5068c6aeb16ec169d8a72b7d0603d9821ccae0beeddcd605`. This remains synthetic infrastructure evidence: real training, source collection, model choices, outcome opening, and hardware dispatch are all still zero, and overall progress remains 97.34%.

## Complete resource reporting and transitive authorization seals

The protected result now carries a content-addressed provider resource inventory. For fresh TD-MPC2 and task-policy runs it reports trainable parameters, optimizer steps, examples consumed, accelerator identity and time, peak accelerator memory, and terminal checkpoint bytes directly from independently verified run artifacts. The three-policy provider reports sums across its independent runs and the maximum per-run peak memory. The nonlearned persistence controller reports zeros with an explicit nonlearned scope.

For our historical Round 676 ensemble, the inventory reports exactly 1,495,872 deployed trainable parameters, 18,000 optimizer steps, and the sum of the three terminal checkpoint byte sizes. Historical logs did not retain a single unambiguous transition-example total, accelerator time, or peak memory. Those values are reported as `null` with field-specific reasons rather than estimated or silently treated as zero. This preserves scientific comparability without inventing evidence that was never recorded.

The inventory is committed inside the four-system choice freeze, copied into the protected result, and independently recomputed against its commitment. The current completion verifier passes 15 of 15 checks with evidence ID `48f7dd7e251e45810c9a2c6d3d7a0276619c8dcb28cd788b2457cb20bac85110`. The provider bundle passes 18 of 18 with evidence ID `ef52130c3d0421e104179877153f43d583c8ade455f0b8f6399df5dad3f644fd`.

Authorization sealing was also extended transitively. Choice authorization now binds the runner, choice-execution core, and provider bundle. Protected-open authorization binds the runner, evaluation core, and independent verifier. A code change in any decision-critical imported module therefore invalidates authorization even when the top-level runner is unchanged.

After these changes, the choice-runner preflight passes 23 of 23 checks twice with evidence ID `791ea0b71539524575ccde7a83ea0cdb3608916d510d2225c6ca158ecca698f5`. The protected evaluator remains 17 of 17 with evidence ID `ce23c22e0e34e8ff7853a0f3760c43d145e30b4c282080a22a011e896aad7537`. The complete one-open runner passes 20 of 20 twice with evidence ID `5161048719047041304bc2edd9cdfaf7f7c0d21aa4586d52684ed57353d66339`. The campaign-template audit remains 18 of 18 with current evidence ID `b4cab83eff486a490764f7a95676f4b9564525ffc148083bacf81af1019b9dba`.

These new evidence IDs supersede the earlier current IDs documented above because the sealed dependency hashes and result schema changed. No real training or protected execution occurred. Overall evidence-gated progress remains 97.34%.

## Consolidated operator runbook and readiness audit

`specs/round678_end_to_end_operator_runbook.json` now records the exact seven-stage execution order, required authorization templates, commands, expected artifacts, retry rules, completion conditions, and present truth. It distinguishes simulator-comparison completion from overall research-to-product completion, which additionally requires authentic external robot or exact-controller HIL, timing and safety evidence, and deployment acceptance.

`audit_round678_end_to_end_readiness.py` verifies this runbook against the current runner hashes, evidence IDs, false authorization templates, real-artifact counts, authority state, and progress ledger. The current audit passes 40 of 40 consistency checks with evidence ID `01dca0e44a0f2b1158fe7c42d8f6a346efb02fc1c2402322f57cfae55737fa23`.

Passing this audit does not mean execution readiness. It explicitly reports `simulator_execution_ready: false`, `overall_research_to_product_complete: false`, and four open blockers:

1. explicit authorization and execution of the four real training runs;
2. a genuine zero-overlap 90-episode campaign with independent custody;
3. separate choice-freeze and one-open authorizations and execution; and
4. authentic external robot or exact-controller HIL.

The collector gap has now been closed at the infrastructure level. `collect_round678_fresh_simulator_campaign.py` can create 30 new episodes per task, execute all eight candidates after exact same-seed resets, publish outcome-free requests, and write successor, utility, reward, and success records only to a distinct custodian output. A one-use, hash-bound authorization receipt must be consumed before environment creation.

The development-only collector preflight exercises one episode for each of PickCube, PushCube, and PegInsertionSide (24 total candidate branches). It passes 14/14 checks twice with maximum complete reset-state error `0.0`, deterministic candidate construction, zero historical-seed overlap, false-authorization rejection, receipt reuse rejection, and strict public/held outcome separation. Evidence ID: `05befc9528ecfbed0bdfbc6bb93d62ee6ecbfab9e60b5c86ebc26d1e3c95a6b4`.

The refreshed end-to-end readiness audit passes 40/40 checks (evidence ID `01dca0e44a0f2b1158fe7c42d8f6a346efb02fc1c2402322f57cfae55737fa23`). The open blocker count is now four: authorized real baseline training, the authorized real 90-episode fresh campaign with independent custody, authorized choice-freeze/one-time outcome opening, and authentic external robot or exact-controller HIL evidence. No real training, protected collection, choice execution, outcome opening, or hardware dispatch occurred. Therefore overall progress remains 97.34%; infrastructure completion alone earns no experimental or product-completion credit.

## Collection authorization operator workflow

The protected collection no longer requires anyone to hand-edit hashes or calculate a canonical authorization identity. `prepare_round678_fresh_collection_authorization.py` binds the current collector runner, collector core, frozen specification, training tensor, simulator revision, episode count, candidate count, and seed base. Its default output is a correctly formed but non-executable draft. A true one-use authorization can only be produced with the explicit `--authorize` flag plus an operator identity, independent custodian identity, and unique nonce. The output path is created exclusively, so an existing authorization cannot be silently overwritten.

`verify_round678_fresh_collection_authorization.py` independently rejects false drafts when real authority is required, stale artifact bindings, broadened training/choice/open/hardware authority, identity tampering, unexpected fields, retries, and malformed identities. The workflow preflight passes 16/16 checks twice with evidence ID `c16aed9980bfe79bd207347de37a113b8334ca28d57e35aa3b26be3ec2b62015`. It created no real authorization and executed no collection, training, protected opening, or hardware action. Progress therefore remains 97.34%.

## Four-run training authorization package

The four baseline runs now have a campaign-level zero-code authorization workflow. `prepare_round678_training_authorization_package.py` creates exactly four runner-compatible authorization files for the frozen TD-MPC2, PickCube policy, PushCube policy, and PegInsertionSide policy run IDs. The package commits the campaign, sealed runner, runner preflight, development tensor, per-file identities, operator identity, independent oversight identity, and unique campaign nonce. Its default mode produces four non-executable drafts with zero optimizer-step authority; the explicit `--authorize` flag is required to grant the frozen ceilings of 6,000, 3,000, 3,000, and 3,000 steps (15,000 total).

`verify_round678_training_authorization_package.py` checks all four files as one unit and rejects missing runs, changed step ceilings, stale runner bindings, widened protected-data or hardware authority, retries, and file-commitment changes. The workflow passes 17/17 checks twice, and its actual CLI draft path also passes. Evidence ID: `4d4886e276590cc51f4e849b1e27e9acd6678d35362c454753bb902d15a88539`. No real authorization or optimizer step was created, so this improves operator readiness without increasing evidence-gated progress beyond 97.34%.

## Outcome-blind choice authorization workflow

The four-system choice freeze now has its own zero-code authorization builder and verifier. `prepare_round678_choice_authorization.py` refuses to prepare a record until it can validate both a four-run completion certificate and a fresh-input package with valid custody. It then derives and commits the choice runner, choice core, trained-provider bundle, completion identity, input-manifest hash, custody identity, episode count, and exact four-provider execution budget. For the preregistered 90 episodes, that budget is exactly 360 provider executions.

Draft mode remains non-executable. Real choice authority requires `--authorize`, remains single-use and zero-retry, and explicitly excludes protected-outcome opening and hardware dispatch. `verify_round678_choice_authorization.py` independently rejects invalid completion state, stale dependencies, modified identities, and widened authority. The workflow passes 16/16 checks twice with evidence ID `9738024f71faef1de1d0e1a31f8320409b775093620c72f4a791956265697ff9`. No real provider execution, choice freeze, protected opening, or hardware action occurred, so progress remains 97.34%.

## Custodian-separated one-open authorization workflow

The final protected simulator gate now has two explicit role-separated preparation steps. `prepare_round678_protected_outcome_custody.py` is the custodian-side command: after all four choices are frozen, it commits the still-hidden outcome file, fresh-input custody identity, choice-freeze identity, episode count, custodian identity, zero open count, and zero-retry rule. The committed outcome must remain inside the custodian package root.

`prepare_round678_protected_open_authorization.py` is the independent-operator command. It consumes only custody metadata, binds the sealed campaign, one-open runner, evaluation core, independent verifier, input custody, choice freeze, and outcome custody, and defaults to a non-executable zero-open draft. Only `--authorize` grants exactly one opening. `verify_round678_protected_open_authorization.py` verifies those bindings without reading protected outcome bytes.

The workflow passes 18/18 checks twice with evidence ID `917cb034f5d4c286ca20df91820ccea4482703c18734de45cdb13955fa78e3eb`. It rejects stale evaluator code, two-open budgets, already-opened custody, custody tampering, false drafts used as real authority, and any attempt to use the same identity as both outcome custodian and opening operator. No real custody, authorization, outcome read, protected result, or hardware action occurred; progress remains 97.34%.

## Round 678 external robot/HIL handoff

The existing external product-evidence system was already scientifically stronger than a generic simulator test, but its activation lineage was tied to Round 676. `prepare_round678_external_hil_handoff.py` now bridges an independently accepted Round 678 four-way protected result into that established Round 670/677 campaign machinery. It refuses incomplete or failed simulator results and requires a fully validated, named robot or exact-controller HIL declaration before producing a campaign scaffold.

The handoff freezes the robot and controller identities, Round 678 result and verification identities, all external-campaign dependency hashes, the 256-batch shadow minimum, the 4,096 HIL candidate-outcome schedule, perception provenance, timing and fault-injection safety evidence, external audit, and separate outcome custody. ManiSkill, PyBullet, Gazebo-only output, repository-generated telemetry, and self-signed development evidence remain forbidden substitutes for external product evidence.

The handoff preflight passes 16/16 checks twice with evidence ID `ab8b118fb029c1937ab1d4d15e802fb43ca41646aa2ca70a89260e528bbb0e9f`. It creates only a zero-authority campaign scaffold: no real target is declared, no external evidence is accepted, and no hardware dispatch, deployment approval, physical execution authority, or percentage credit exists. Progress remains 97.34% until authentic external evidence completes the established campaign gates.

## Read-only research-to-product control plane

`inspect_round678_research_to_product_state.py` now turns the seven-stage runbook into one read-only operator status command. It derives state from the audited progress ledger, reports the current gate, and returns one exact next action and command. It does not accept user-typed success claims as completion evidence and contains no training, collection, choice, outcome-read, or hardware-execution path.

The state machine covers 17 actionable intermediate states from authorization preparation through deployment acceptance. It enforces count ceilings of four training runs, 90 fresh episodes, 360 frozen choices, and one protected opening, while rejecting completion claims that appear before their prerequisites. Its current preflight passes 10/10 checks twice with evidence ID `4bce0708fa8e66c972083707f8507884c108595dc256614147d0fee76ebae439`, superseding preserved failed evidence `048e3ffc7cafb292db7d43ab4258989e4986e04f8e863895c3a80b43826745a9` from an over-broad static token check.

The current report truthfully identifies `authorize_and_verify_four_training_runs` as the active gate and `independent_operator_review_and_issue_training_authorization` as the next action because the non-executable draft is already ready. It reports simulator comparison incomplete, overall research-to-product incomplete, zero hardware dispatch, no physical execution authority, and unchanged 97.34% progress.

## Exact-batch training environment preflight

The current machine is now measured rather than merely assumed to support the frozen campaign. `audit_round678_training_environment.py` executes development-only forward/backward probes at the exact preregistered batch sizes on `cuda:0` while creating no optimizer and applying no parameter update. It verifies the current training tensor, all TD-MPC2 loss gradients, all three task-policy gradients, parameter immutability, runtime versions, disk capacity, and GPU headroom.

The probe passes 12/12 checks twice with evidence ID `461753b2c5ee66438d30a82d43be487adf8b451ab42cff1e938fd32bd0e0344b`. The detected device is an NVIDIA GeForce RTX 4060 Laptop GPU with 8,585,216,000 bytes of VRAM. The exact TD-MPC2 batch peaks at 241,954,816 allocated bytes, and each exact policy batch peaks at 20,928,000 bytes. The frozen campaign represents 15,000 optimizer steps and 6,912,000 training-example consumptions. These measurements show environment compatibility, not completed training or a runtime-duration guarantee. Optimizer steps, parameter updates, protected reads, and hardware dispatch all remain zero; progress remains 97.34%.

## Persistent training authorization handoff

`build-round678-operator-handoff/training-authorization-draft` now contains a persistent, fully bound four-run review package with package ID `29a2fc0cc02608491a1d9baf1dc7e36ed1d981469429a0468fd433400322c5db`. It is deliberately non-executable: `authorized` is false, its optimizer-step ceiling is zero, and it grants no calibration, protected-data, hardware, deployment, or physical-execution authority. `build-round678-operator-handoff/README.md` gives the independent operator the exact review, issuance, verification, staging, training, and completion-verification commands.

During this handoff work, an integration mismatch was found and fixed: package authorization filenames were not the canonical paths later required by the completion verifier. `stage_round678_training_authorizations.py` now verifies a true four-run package, refuses false or stale drafts, copies exact bytes exclusively to `build-round678-training/authorizations/<run-id>.json`, and records a staging receipt. The staging workflow passes 9/9 checks twice with evidence ID `ed7412b2eaad6c38d5f4641e8f71456eff121d13a86edfe61859a92dd75a3046`. The persistent operator handoff passes 12/12 checks twice with evidence ID `b9f1392cba56d1fb728118367cb01bd5135e6022da2abc56b36b4246935b2967`.

No true authorization has been issued or staged, and no training has started. The remaining action at this gate is now specifically an independent human/organization decision: review the frozen campaign and issue a new true package with real operator and oversight identities plus a unique nonce. Progress remains 97.34%.
