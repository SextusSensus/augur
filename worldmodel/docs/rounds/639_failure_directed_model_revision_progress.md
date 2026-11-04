# Round 639 Failure-Directed Model Revision Progress

Status: sealed; 10/10 gates pass; no score awarded  
Overall completion: 94.40% (94% shorthand)  
Actual training: 2%  
Repository hardware dispatch: false  
Physical execution authority: false

## Gate 1 — failure-bound revision objective — passed

- The compiled objective binds the exact Round 638 seal, verdict, long-horizon,
  uncertainty, and counterfactual evidence identities. It preserves exactly the three
  measured failures rather than rewriting predictions or relaxing thresholds.
- Horizons 1, 4, and 8 receive normalized weights. The objective combines absolute
  Huber state error, event BCE, heteroscedastic Gaussian NLL, relative-drift hinge,
  uncertainty-sharpness hinge, pairwise selective-risk ranking, and paired-action
  counterfactual-effect MSE.
- Proper likelihood is mandatory alongside sharpness, preventing a trivial zero-radius
  solution. Absolute endpoint loss remains alongside the relative-drift term, preventing
  the model from satisfying drift merely by worsening short-horizon predictions.
- Evidence substitution, failure/horizon omission, unnormalized weights, proper-score
  removal, post-hoc drift relaxation, sharpness-collapse permission, package tampering,
  repository-training authority, and deployment authority fail closed. Deterministic
  relocation and all 16/16 checks pass.
- Revision objective:
  `ff32e2c6188ced87fa133ccf068a41e42d4d3043ce06132d99f64e6b37c4e0c4`.
  Evidence identity:
  `d47a98d631457b0d303ddacc534b5e558f0fd083e5875ebcd9cfb6650218e195`.

Gate 1 proves a fixed mathematical objective compiler only. It executes zero optimizer
steps, consumes zero training rows, and does not demonstrate external improvement.

## Gate 2 — revision trajectory batch — passed

- A typed development-training fixture contains two complete paired-intervention causal
  groups spanning arm/mobile embodiments and contact/obstacle regimes. Each group has
  one shared recurrent history and exactly two distinct `do(action_sequence=...)`
  branches.
- Four branches provide 32 masked action steps and twelve typed targets at horizons 1,
  4, and 8. SI state units, normalized action semantics, step timing, event domains,
  history masks, action masks, and target masks are explicit.
- The boundary rejects evaluation/test roles, Round 638 case reuse, objective lineage
  substitution, unit or horizon changes, incomplete causal pairs, mask mismatches,
  invalid event targets, evaluation-leakage authority, and package tampering.
- All 16/16 checks pass. Batch identity:
  `3f66fb96f222260f00423a54bf85eba7815854ce30336f90734308616c8ec583`.
  Evidence identity:
  `d6efa425efff0f918610a55161da1dca1654d5f86388bce48b2e8b4152759b39`.

Gates 1–2 pass 32/32 checks. The batch consumes zero Round 638 evaluation cases and
executes zero optimizer steps.

## Gate 3 — differentiable reference loss — passed

- A float64 PyTorch autograd reference evaluates all seven frozen terms over four
  paired branches and twelve horizon points. The reported total is the exact sum of
  the seven weighted components; raw and weighted values remain separately visible.
- State, contact-logit, constraint-logit, log-scale, and uncertainty gradient families
  are finite. Independent central differences match selected state and uncertainty
  gradients with relative errors `1.84e-9` and `8.27e-8`.
- Batch substitution, prediction omission, tensor-width mismatch, nonfinite logits,
  negative uncertainty, optimizer authority, report tampering, and manifest tampering
  fail closed. Determinism and deep relocation pass.
- All 16/16 checks pass. Report identity:
  `8d444884a3ecbb06102b9244d6a6e1778d4050849b9c3cf0d8197f169d3df67d`.
  Evidence identity:
  `63c51e841e45cfb866751db92fd9c36493f71aaef05c4c78d5a46f8d84d72c62`.

Gates 1–3 pass 48/48 checks. This verifies loss values and gradients only; no optimizer
step or checkpoint update occurs.

## Gate 4 — horizon-drift regularization — passed

- The audit exposed two genuine shortcuts. A drift-only gradient lowers its penalty by
  inflating H1 error, while the ordinary combined gradient lowers all absolute errors
  but increases the drift penalty because H1 improves faster than H8.
- A frozen 128-sweep cyclic half-space projection constrains the update direction to
  descend H1, H4, H8, both H4/H1 and H8/H1 ratios, and the registered drift penalty.
  The probe lowers weighted RMSE from `0.001486/0.004865/0.012268` to
  `0.001395/0.004167/0.011463`; H8/H1 drops from `8.2554` to `8.2168`.
- The drift penalty falls from `4.0154e-5` to `3.4604e-5`. All projected directional
  derivatives are nonnegative before applying the negative-gradient step.
- Lineage/prediction changes, upstream loss tampering, report tampering, and manifest
  tampering fail closed. All 16/16 checks pass. Audit identity:
  `82fd8d30a6f419f05a898d5a40099a3c7afdb794a2bc5ad749f431f946258a76`.
  Evidence identity:
  `062d668e6a4307ee4d1cd188c921434f7c8adb500ce51485aec593bc3e8ae0d9`.

Gates 1–4 pass 64/64 checks. The update is a counterfactual gradient probe only; no
optimizer or checkpoint mutation occurs.

## Gate 5 — proper uncertainty objective — passed

- The loss now defines total radius as `epistemic_radius + RMS(aleatoric_scale)` for
  sharpness, coverage-deficit, and selective-risk terms. This corrects the earlier
  separation that allowed epistemic sharpness and aleatoric likelihood to optimize
  disconnected quantities.
- Collapsing total radius to its numerical floor produces coverage deficit
  `5.7587e-5` and Gaussian NLL `3442.56`, compared with baseline deficit `0` and NLL
  `-3.6877`. An error-matched scale reaches NLL `-5.2350` with negligible deficit.
- An overwide radius of `2.0` produces sharpness penalty `3.462`. Both epistemic radius
  and aleatoric log-scale receive nonzero gradients from uncertainty-only terms.
- Upstream loss, report, and manifest tampering fail closed; determinism and relocation
  pass. All 16/16 checks pass. Audit identity:
  `d7be59bc4c18d334ded1e006be20abe09b85209e8621f7f3f00a326da72adc45`.
  Evidence identity:
  `2adc93b35bbb1b3e00d0fe1908e154e7f813b1104a056df995e4ba2762b0366b`.

Because the scientific formula changed during this audit, Gates 1–4 were rebuilt and
replayed under the corrected identities. Gates 1–5 pass 80/80 checks. No training or
checkpoint update occurred.

## Gate 6 — selective-risk ranking — passed

- A deliberately inverted probe contains twelve comparable sample pairs and twelve
  discordant uncertainty orderings; six realized-error ties are explicitly excluded.
- The frozen pairwise-hinge gradient step reduces ranking loss from `0.041` to `0` and
  discordant pairs from twelve to zero while leaving all predicted physical states
  unchanged.
- Adding a uniform `0.5` radius increases mean total radius from `0.05674` to `0.55674`
  but leaves ranking loss unchanged at `0.041`. Uniform uncertainty inflation therefore
  cannot satisfy the samplewise ordering objective.
- Upstream loss, report, and manifest tampering fail closed; determinism and relocation
  pass. All 16/16 checks pass. Audit identity:
  `234206ed1634a7e2091a7b376befdac0ad7c052790f38ac74033b8085ff03367`.
  Evidence identity:
  `449cb56610c17c33b26b72d7823d52d3430cae0eca12246ef4f0c93ee407de56`.

Gates 1–6 pass 96/96 checks. This is a gradient probe, not a trained-model result.

## Gate 7 — counterfactual-effect preservation — passed

- Collapsing both branches of each causal pair to their midpoint raises paired-effect
  MSE from `0.0001764` to `0.0073292`, so a model cannot improve apparent stability by
  erasing intervention consequences.
- A counterfactual-only gradient moves the collapsed probe toward the correct paired
  effects. The full revision direction then adds counterfactual MSE to the frozen
  half-space constraints used for horizon drift.
- One audit step reduces H1/H4/H8 RMSE, H4/H1 and H8/H1 ratios, drift loss, and
  counterfactual MSE simultaneously. Counterfactual MSE falls to `0.0001507`; all seven
  projected directional derivatives are nonnegative.
- Upstream loss, report, and manifest tampering fail closed; determinism and relocation
  pass. All 16/16 checks pass. Preservation identity:
  `61bafe9986f56a8584ac53d5cfd41c880c2a776ffe4ebd218fac20100b923341`.
  Evidence identity:
  `3383bcdf2e7005e670287d3e49326203dd16226dd27a4e458dfda793bffa210c`.

Gates 1–7 pass 112/112 checks. These remain counterfactual gradient probes, not model
training or external performance evidence.

## Gate 8 — user-owned backend adapter — passed

- One compiled adapter binds all seven exact upstream evidence identities and 112
  focused checks into a recurrent tensor contract with causal-group, branch, horizon,
  and component axes.
- User backends must provide recurrent prediction, revision-loss, backward,
  conflict-projection, and metrics callbacks. Autograd, deterministic replay, finite
  rejection, gradient clipping, and non-executable checkpoint formats are mandatory.
- Optimizer ownership remains with the user. Round 638 evaluation reuse, post-test
  objective updates, repository optimizer steps, self-binding, and authority escalation
  fail closed.
- All 16/16 checks pass. Adapter identity:
  `a538a1e585ae1b30d93bebbfba909d2eb21aa4ab98d842f2553e95c91b6cf524`.
  Evidence identity:
  `70c238ae7646842d470a59f294faf4b90ccd549a470cc53a80c5513bd3053f35`.

Gates 1–8 pass 128/128 checks. The adapter makes the mathematics consumable by a
user-supplied trainer but performs zero training calls, optimizer steps, or writes.

## Gate 9 — no-code revision workflow — passed

- One JSON binds nine inputs, all eight upstream evidence identities, and nine ordered
  operations from failure-directed objective compilation through external-training
  handoff.
- The compiler rebuilds and embeds all eight stages, nine inputs, and eight evidence
  records into a self-contained offline bundle. It emits the exact backend adapter and
  five required callbacks plus four concrete user actions.
- Input/path traversal, operation omission/reordering, evidence substitution, training,
  optimizer, network, and deployment escalation, nested input/stage/evidence/handoff
  tampering, summary/manifest tampering, and relocation attacks fail closed.
- All 16/16 checks pass. Workflow bundle:
  `67f3f4be6e81abbe7539dca3c96ce86834d0fcd58dd781b318894be0d5818fe7`.
  Handoff:
  `ac45a98b686ab2c806605a6d7a7c213194f2b727cfb0a7ed3156f2aad5ee787f`.
  Evidence identity:
  `1dce5677d488d1fb3f7afdaa4178c298aacf1a789a39fc5086a9df9e40f238ec`.

Gates 1–9 pass 144/144 checks. No training or external-improvement claim is made.

## Gate 10 — packaging and complete regression — passed

- The contract was frozen before execution and binds all nine exact focused evidence
  identities, 144 focused checks, the Round 638 seal, eleven installed Python files,
  nine installed CLIs, and the expected 420 registered tests.
- A fresh MSVC/Ninja Release tree completed 1,009 strict build/install actions under
  warnings-as-errors. All eleven source modules and nine CLIs match the installed
  copies byte-for-byte; the installed no-code workflow has the same functional digest
  as the source implementation.
- The seal independently replayed every focused harness, verified the predecessor
  chain, compiled the Python surface, and accepted the JUnit transcript only after
  all 420/420 registered tests passed with zero failures, errors, or skips.
- Seal evidence identity:
  `152cbfa5b3d5d3ef3fa64199f633dc36382e8a4ecd48f0e31b0beaa59e0572bc`.

Round 639 seals at 10/10 gates and 144/144 focused checks plus 420/420 complete
regression tests. Overall research-to-product completion remains 94.40% because this
round provides revision infrastructure—not trained weights, held-out external model
improvement, calibrated real-world safety evidence, or robot hardware validation.
