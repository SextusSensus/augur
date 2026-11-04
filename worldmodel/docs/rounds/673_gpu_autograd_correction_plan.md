# Round 673 — GPU-safe causal rollout correction

Status: development training complete; held-out evaluation not yet opened  
Predecessor: Round 672 positive-step failure evidence
`400d4b41d97880c944ce467d6d8d671147531caf79619741a9586880fd8e0428`

## Purpose

Correct the GPU autograd defect without altering or retrying Round 672. The scientific
model, datasets, roles, horizons, loss weights, budgets, seeds, and acceptance criteria
remain unchanged. Only tensor composition and the pre-authorization execution audit may
change until equivalence is proved.

## Failure hypothesis

Round 672 uses slice assignments while composing dynamic proposals and wrapped native
coordinates. CPU zero-step probes did not expose a version-counter conflict. After one
GPU optimizer step, the next mixed-task backward encounters an `AsStridedBackward0`
version mismatch. The hypothesis is implementation-specific and must be falsifiable;
passing a single isolated batch is insufficient.

## Gates

1. Bind and replay the exact Round 672 failure, authorization consumption, lone metric,
   changed parameter digest, zero checkpoints, and no-retry verdict.
2. Implement a new functional rollout composer with no differentiable slice mutation.
   Preserve numerical equality for nonwrapped proposals and wrapped-coordinate meaning.
3. Run zero-optimizer-step CPU and CUDA probes over consecutive ALOHA → DROID → Panda
   batches, both rollout modes, horizons 1/2/5/10/25, and every neural ablation. Backward
   graphs must be freshly cleared; model parameters must remain byte-identical.
4. Prove dynamic proposals, losses, masks, schedules, seeds, source isolation, and
   parameter inventory remain equivalent to the frozen Round 672 contract wherever the
   former implementation is defined.
5. Freeze a new execution source and one-use authorization only after independent
   substitution, future-state leakage, alternate-output, and consecutive-GPU mutation
   tests pass.
6. Execute the complete preregistered 38,000-step development campaign once. Any new
   positive-step failure is final for Round 673.

No Round 672 output may be removed, overwritten, resumed, or used as initialization.
No protected target, external seed, hardware command, deployment, or physical authority
is permitted during these gates. Product progress remains 97.34% until evidence proves
a learned capability rather than execution infrastructure.

## Gate 1 result — failure reproduced and functional correction passes

The exact Round 672 step-two DROID batch reproduces the CUDA failure without an optimizer
update. Autograd identifies the wrapped-error slice assignment as the forward origin of
the `CosBackward0` / `AsStridedBackward0` version mismatch. This makes the cause concrete
rather than inferred from the original stack trace.

The new composer uses functional stacks and concatenations for rollout-state injection,
dynamic proposals, native composition, and wrapped coordinates. Its AST contains zero
subscript stores. A second pre-authorization defect is also frozen: DROID gripper changes
are sparse, so IQR is exactly the `1e-6` floor while development-train residual standard
deviation is `0.0271777641`. The fallback applies only when IQR equals the floor; all 31
nondegenerate scales remain byte-identical.

On the identical 128-row DROID batch, loss falls from `10,493,795` to `2.14065218` and
CUDA gradient norm from `127,558,280` to `9.68781471`. CPU and CUDA corrected losses
agree within `7.1526e-7`; both backwards pass; parameters remain unchanged. All three
physics proposals remain numerically equivalent. Correction checks pass 13/13 and
independent replay/substitution checks pass 8/8. Receipt:
`838d194ce2ca164111f9afd02d30d222d32f325f4a32b05ca0a92e43ea0e95cc`;
evidence identity:
`b4040766e886fe325c4e72d17dbaa2d2a9619e7a581c9d03c6ac82aba7531866`.
Optimizer steps remain zero and training remains unauthorized.

## Gate 2 result — consecutive mixed-task CPU/CUDA matrix passes

Gate 2 uses the same initialized model per device across consecutive ALOHA, DROID, and
Panda batches. The primary matrix covers all five horizons and both rollout modes on CPU
and CUDA: 30 cells per device, 60 total. A separate CUDA matrix covers all seven neural
variants on all three tasks: 21 additional cells. Gradients are cleared between cells,
but no optimizer object or update exists and parameter digests remain unchanged.

All 81 forward/backward graphs are finite. Primary active-gradient counts are 63 without
contact and 65 with Panda contact. Disabled components correctly reduce counts to 57/59
for no-body/no-task and 62/64 for no-relations; the first audit rejected the generic
count expectation before this structural rule was made explicit. Maximum CPU/CUDA
relative loss difference is `2.2612e-6`; peak CUDA allocation is `41,682,944` bytes.

Gate checks pass 14/14; independent replay and source substitution checks pass 9/9.
Receipt: `394d3736a13c43707f34c2fa362c5ba14b6a72303ccf40a36febefea397cc6f7`;
evidence identity:
`30f27df6fc6951da6295ca2bd452768299a51cebd366a6a6ae505586d231b3df`.
Optimizer steps remain zero, training remains unauthorized, and progress stays 97.34%.

## Gate 3 result — functional equivalence is exact where defined

Gate 3 separates implementation correction from normalization correction. For each of
three tasks, five horizons, and two modes, the functional composer is evaluated with the
old residual scales restored. Across all 30 cells, old and new losses are exactly equal;
maximum absolute difference is zero. Dynamic physics proposals are also exactly equal.

The scale audit identifies precisely two permitted changes: DROID index 6 from the
float32 representation of `1e-6` to `0.0271777641`, and Panda index 2 from the floor to
`1.1201422e-6`. ALOHA has no scale change; every other scale is byte-identical. All 75
tensor artifact hashes, the deterministic schedule, masks, architecture, and 545,540
parameters remain unchanged. No Round 672 model state is imported.

Gate checks pass 11/11; independent replay and substitution checks pass 9/9. Receipt:
`f1d835cb5d41d6a1b222614166b6f315e1838f447dae728a79f3d5f3fcee3a4b`;
evidence identity:
`3c4e35745c81c6526b004f2a6f586d3592a9f149f0c799aaa27fe98e976bac7b`.
Training remains unauthorized and progress remains 97.34%.

## Gate 4 result — corrected execution wrapper passes

The Round 673 execution wrapper imports only the audited scheduler, checkpoint, and
optimizer primitives from Round 672; task loading and rollout loss are bound to the
functional Round 673 composer. It accepts no Round 672 model or optimizer state. Exact
output binding, source custody, zero-step CUDA execution, substitution refusal, and
one-use behavior pass 14/14; independent replay passes 9/9. Evidence identity:
`50090248070289439c23bd303bef7bc2eafa74aee347b86dd025e078158e9cbd`.

## Gate 5 result — one-use campaign authorization passes

The authorization freezes eleven unique seeds and output paths: three 4,000-step
primary members, five 4,000-step ablations, and three 2,000-step task specialists.
The total is exactly 38,000 optimizer steps. All outputs and the central registry are
absent before consumption; an alternate-output probe is rejected before creating
either. Round 672 failure evidence remains immutable and state import is forbidden.
Independent authorization verification passes 26/26. Authorization ID:
`136c0e25dc0f47f5e3b6e57a91aceba473b6bc8c5ad78b6168e82306fe7cadb2`;
evidence identity:
`587c0763b1f7b3cbc419a63d3eae0316919dc723642d70627fa7448b4a139415`.

## Gate 6 result — complete development campaign passes integrity audit

All eleven runs terminate exactly at their frozen budgets: 12,000 primary, 20,000
ablation, and 6,000 specialist steps. The campaign contains 38,000 finite metric rows,
76 content-addressed checkpoints, eleven unique one-use receipts, eleven unique terminal
results, 76 unique checkpoint identities, and 38,000 distinct parameter digests. Task
use is balanced to 12,672 ALOHA, 12,664 DROID, and 12,664 Panda steps; rollout use is
22,800 teacher-forced and 15,200 closed-loop steps. Every individual run passes 19/19
artifact checks, and the campaign audit passes 15/15. Campaign evidence identity:
`fb93e0eef11f00f836ab149c969ec62cb722627a251d5c059c4f6f526d6abc0b`.

Training completion proves executable learning and reproducible artifact custody, not
physical-world reasoning or decision competence. Large but finite pre-clip gradients on
difficult long-horizon batches are preserved in the metric streams. Product progress
therefore remains 97.34% until the preregistered held-out prediction, calibration,
causal action-sensitivity, stress, and decision gates establish learned capability.
