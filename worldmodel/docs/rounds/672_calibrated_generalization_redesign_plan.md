# Round 672 — Calibrated Generalization Redesign

Status: active after Gate 5  
Entry progress: **97.34%**  
Predecessor: sealed Round 671 rejected campaign  

## Purpose

Round 671 proved that one typed state/action interface and one shared architecture are
not sufficient for task or embodiment generalization. Round 672 redesigns the learning
problem around the observed failures instead of retuning opened tests.

The target remains one nonvisual physical-reasoning system that can predict consequences,
rank actions, expose uncertainty, and integrate with different robots through explicit
native adapters. It does not add image or video generation.

## Bound evidence from Round 671

1. Within represented development tasks, action-conditioned prediction beats persistence.
2. Episode uncertainty coverage fails for ALOHA and narrowly fails for Panda.
3. Zero-shot insertion is slightly worse than persistence and lacks action effect.
4. Zero-shot xArm is far worse than persistence because body/controller scale and dynamics
   do not transfer through descriptor tokens alone.
5. Maximum one-step epistemic uncertainty applied across 80 rollout steps rejects every
   Panda decision tree, even though raw learned nominal rankings contain useful signal.
6. The stress opening exposed an avoidable policy/loader schema mismatch after target
   access, showing that protected execution contracts require dry structural validation.

## Redesign hypotheses

### H1 — Multi-step dynamics training

Train one-step and multi-step objectives jointly:

\[
\mathcal L_{dyn}=\sum_{h\in\{1,2,5,10,25\}}w_h
\left\|M_h\odot\left(\hat s_{t+h}-s_{t+h}\right)\right\|_{\Sigma_h^{-1}}.
\]

Teacher-forced and closed-loop rollouts remain separate metrics. Horizon-specific target
scales and wrapped/discrete losses prevent long-rollout calibration from reusing an
incompatible one-step threshold.

### H2 — Hierarchical shared and native dynamics

Use a shared causal core plus body/task adapters:

\[
z_t=E_{b,\tau}(s_t),\quad
z_{t+1}=F_\theta(z_{\le t},u_t,c_t),\quad
\hat s_{t+1}=D_{b,\tau}(z_{t+1})+P_b(s_t,a_t).
\]

The shared core models relational dynamics; native encoders, decoders, controller delay,
and physics proposals remain body-specific. Descriptor tokens no longer carry the entire
burden of scale and controller transfer.

### H3 — Calibrated task adaptation

New tasks receive a bounded adapter-training route with frozen shared-core weights. A
company may supply structured episodes through the no-code pipeline. Adaptation data,
calibration data, and final evaluation data must be episode-disjoint. Zero-shot and
adapted claims are reported separately.

### H4 — Embodiment normalization from semantic support data

Unseen bodies require a support-only normalization role before evaluation. Publisher-
native coordinates remain unresolved where necessary, but robust location, scale,
wrapped-angle convention, response delay, and action sensitivity may be estimated from
support inputs without evaluation targets. No target-derived normalization is allowed.

### H5 — Horizon-conditional uncertainty and fallback

Calibrate uncertainty separately by task, body, horizon, and rollout mode:

\[
q_{b,\tau,h}=\operatorname{Quantile}_{1-\alpha}
\frac{d_h(\hat s,s)}{\sqrt{\sigma^2_{aleatoric,h}+\sigma^2_{epistemic,h}}}.
\]

Decision eligibility uses the horizon actually planned. A one-step threshold may never
be reused as a universal maximum over a long scenario tree.

### H6 — Protected-execution schema proof

Before any protected value is read, a value-free structural witness must prove that the
policy, loader, role certificate, expected fields, shapes, hashes, and output transaction
compose. A failed structural proof consumes no scientific opening. After target access,
failure is final and no retry remains allowed.

## Ten gates

1. **Failure-derived requirements audit.** Bind every Round 671 result and translate each
   failure into a testable requirement without opening new data.
2. **Fresh-source and support-role audit.** Identify at least one fresh task and one fresh
   embodiment source with qualified nonvisual semantics and explicit historical exposure.
3. **Hierarchical representation contract.** Freeze shared latent quantities, native
   adapters, support normalization, delays, masks, goals, contacts, and reversibility.
4. **Multi-axis roles and structural witnesses.** Commit train, support, calibration,
   within-domain, task-transfer, embodiment-transfer, stress, and decision roles.
5. **Architecture, losses, and budget preregistration.** Freeze shared/native parameter
   allocation, multi-horizon objectives, seeds, steps, ablations, and retry rules.
6. **Development-only training.** Train the shared core and declared native adapters;
   preserve every checkpoint, sample order, step, and failure.
7. **Support adaptation and horizon calibration.** Fit only allowed support adapters and
   horizon-specific uncertainty without changing protected acceptance rules.
8. **Ordered protected prediction evaluation.** Evaluate within-domain, new task, new
   embodiment, and stress roles once against persistence, analytic, state-only, specialist,
   and action-permutation baselines.
9. **Protected decision evaluation.** Freeze action choices before outcomes and report
   learned utilization, fallback, regret, success, violations, and calibration.
10. **No-code package, independent replay, and seal.** Package only accepted scopes,
    enforce refusals elsewhere, replay every artifact, and update product progress only
    when the fixed rubric is satisfied.

## Minimum acceptance boundary

- Shared/native dynamics must beat persistence on every claimed represented scope.
- Task and embodiment transfer must each pass action-permutation causality checks.
- Horizon-specific empirical coverage must meet its frozen finite-sample requirement.
- Adapted transfer must be compared with zero-shot, from-scratch, state-only, and simple
  controller baselines.
- Decision evaluation must use learned choices on a nonzero preregistered fraction while
  adding no constraint-violation excess over fallback.
- A strong generalization statement requires genuinely fresh external evidence; replay of
  public previously opened roles can only support procedural engineering claims.

## Immediate next action

Gate 6 will construct terminal-safe multi-horizon development tensors and execute the
frozen 38,000-step development campaign. It may read only retained development roles;
external seeds and targets must remain nonexistent, and no hardware or deployment
authority may be created.

## Gate 1 result

Gate 1 binds the exact Round 671 seal and five protected result certificates without
reading any trajectory array. Six failures and two retained signals become nine
traceable requirements:

1. horizon-, task-, body-, and rollout-mode-specific uncertainty calibration;
2. joint teacher-forced and closed-loop multi-horizon training;
3. bounded task adapters with zero-shot and adapted claims kept separate;
4. hierarchical shared/native body dynamics and support-only normalization;
5. horizon-matched decision risk with positive learned utilization and zero added harm;
6. value-free policy/loader/role/output structural witnesses;
7. atomic two-phase multi-source protected evaluation;
8. regression protection for demonstrated within-task action conditioning and ranking;
9. genuinely fresh external task and embodiment evidence for any broad claim.

Every requirement records its mathematical contract, implementation change, acceptance
test, forbidden shortcuts, and owning gates. All eight sealed findings have requirement
owners. Gate 1 passes 16/16 with evidence identity
`80c6889e32cb79cda82b3e086427e556e29b3b6beae26efd289c01dbf2b6a222`.
No values, targets, inference, training, selection, progress change, or physical authority
occurs. Gate 2 must now qualify genuinely fresh task and embodiment candidates plus their
support-role semantics.

## Gate 2 result

Gate 2 prevents a public-source freshness mistake. The pinned NVIDIA BridgeData V2
conversion and upstream WidowX controller provide structured state/action timing and
relative-action evidence, but converted state order, rotation convention, units, and
frame remain unresolved. Because the package predates this campaign, it is qualified
only for development support, normalization, delay estimation, and action-sensitivity
analysis; blind and final transfer roles are forbidden.

The protected candidate is the independently maintained Isaac Lab environment
`Isaac-Reach-UR10-v0`, pinned at revision `b0542fe2d45bf91c4e1d9ef6952b9c709c80b4e8`.
It supplies nonvisual relative joint position and velocity, a generated end-effector pose
goal, previous action, six-joint position setpoints, fixed decimation, and a 12-second
episode contract. The UR10 embodiment and reach scope are both new to Round 671.

Freshness is prospective rather than claimed prematurely: no protected target exists.
The model, adapters, uncertainty, and decision policy must freeze before an external
custodian commits an unreleased rollout seed. Support and final episode IDs must be
disjoint; final targets release once only after support adaptation and calibration freeze.
The minimum is 32 support episodes, 64 final episodes, and eight goal bins. Gate 3 may
begin contract design, but protected evaluation and broad generalization claims remain
forbidden. Gate 2 passes 17/17 with evidence identity
`d134322341751730ac1fe4ff5a00f16dda257a3f688ba6eabbc01a3fca8ba9ce`.
No trajectories, targets, inference, training, progress change, hardware dispatch,
deployment approval, or physical authority occurs.

## Gate 3 result

Gate 3 separates three concepts that Round 671 partially conflated: an auditable native
carrier, a learned shared world state, and embodiment/task-specific interfaces. The
lossless carrier has capacity for 32 state, 16 action, 16 goal, and 16 contact values and
round-trips every valid native value exactly. Its slot descriptors are metadata only;
the shared dynamics core is forbidden from branching on native slot position.

The learned design is now

\[
c_t^b=C_b(s_t,a_t,g_t,m_t),\quad z_t=E_b(c_t^b;n_b,d_b),\quad
\hat z_{t+h}=F_\theta(T_\tau(z_{\le t},g_t),u_t,c_t,h),
\]

\[
\hat s_{t+h}=D_b(\hat z_{t+h})+P_b(s_t,a_t,h).
\]

Shared parameters `theta`, body parameters `phi_b`, task parameters `psi_tau`, support
normalization `n_b`, and controller delay `d_b` are separately attributable. The shared
latent uses up to 32 entity tokens, seven entity kinds, twelve quantity families, and
eight typed relational edges. Latent coordinates are not falsely labelled as physical
units.

The UR10 adapter has 25 native context channels: six joint positions, six velocities,
seven end-effector goal values, and six previous actions. It accepts six current joint-
position setpoints, predicts twelve dynamic targets, and exact-copies seven persistent
goal values. The factorial Franka lift adapter has 32 native context channels, eight
actions, 21 predicted state/object values, and three exact-copy goal values. Unit
quaternions, categorical gripper actions, padding masks, and exact native reconstruction fail closed.
Missing contact means unknown rather than no contact. Normalization and delay may fit
only on declared development/support roles and must freeze before final-target release.
WidowX remains support-only until its unresolved state order, units, frame, and rotation
convention receive a semantic manifest.

Gate 3 passes 21/21. Certificate receipt:
`ba367e01ec7541113293fc6808d7d714f85f096cda5d310681ccc38847163fe1`;
evidence identity:
`c429ce3cbc8d92a7de80505531be8f727204c827d90125cbade7ef28a8281d7f`.
No normalization, delay fitting, targets, inference, training, progress change, hardware
dispatch, deployment approval, or physical execution occurs.

## Gate 4 result

Gate 4 detects and removes a confound before data generation. UR10 reach alone changes
both task and body, so it cannot support separate causal claims. The campaign now uses a
factorial pair: `Isaac-Lift-Cube-Franka-v0` for a new task on a represented robot family,
and `Isaac-Reach-UR10-v0` for a new embodiment on the represented reach family. Joint
task-plus-body transfer remains a separately labelled analysis rather than being silently
mixed into either main claim.

Nine roles are frozen: development train/calibration, support train/calibration,
within-domain replay, task transfer, embodiment transfer, stress, and decision. Each
external source receives 32 support-train, 16 support-calibration, 48 transfer-test,
eight stress, and eight decision slots. Across both sources this is 224 slots: 96 support
and 128 final. These are opaque role slots, not simulator seeds or target commitments.
Actual seeds commit only after the complete model and policy freeze.

Every source-role manifest must contain `source_id`, revision, environment fingerprint,
role slots, seed/input/target commitments, input/target/loader/output schemas, custodian,
and release state. Fourteen value-free witnesses prove 32-state, 16-action, 16-goal,
16-contact and multi-horizon target shapes plus loader and output composition. They combine
into atomic transaction witness
`9c5b755d374f239af22258e74475d60fc8cf7e8d88930d68b0a6f28513ed098c`.
No source may import until every witness passes; no partial metric certificate may be
promoted; any failure after target access is final and cannot be retried.

Gate 4 passes 21/21. Certificate receipt:
`3c4c9e521c280b813dfc06e85bb4d521229a7e403a999a26b65043d478afbf69`;
evidence identity:
`574a8c81b40b03d5b338e68a864a20786bb5fd9ec855311890f65dec395e6a73`.
No source import, trajectory value, seed commitment, target creation/opening, inference,
training, progress change, hardware dispatch, deployment approval, or physical execution
occurs.

## Gate 5 result

Gate 5 freezes an executable architecture rather than an aspirational diagram.
`hierarchical_relational_dynamics_v1` uses a 128-wide, three-layer, eight-head Transformer
over at most 32 typed entity tokens. It has no native-slot positional embedding. Typed
relation embeddings aggregate at destination entities before attention; body and task
adapters remain separate. Each model has 545,540 trainable parameters:

- shared relational core: 397,696;
- body adapters: 60,256;
- task adapters: 77,472;
- value/descriptor embeddings and output heads: 10,116.

The three-member primary ensemble therefore has 1,636,620 parameters. It emits native
residual means, log aleatoric variance, contact logits, and validity logits; epistemic
uncertainty is fixed ensemble dispersion and action-ranking disagreement. A disposable
forward probe over two batches, twelve tokens, and seven typed edges produces finite
outputs. Jointly permuting tokens and reindexing edges changes outputs by at most
`2.384185791015625e-7`, validating that native array position is not a hidden coordinate.

Training uses every terminal-safe horizon in `1/2/5/10/25`, with horizon weights
`0.35/0.25/0.20/0.12/0.08` and teacher-forced/closed-loop weights `0.60/0.40`. Continuous
Gaussian NLL plus a Huber guard, wrapped-angle composition, sign-invariant SO(3), contact,
validity, native reconstruction, bounded physics-residual, exact-copy, and mask losses
are distinct. The development budget is 38,000 steps; later support adaptation receives
at most 8,000, for a campaign ceiling of 46,000.

Fixed comparisons include state-only, one-step-only, no-body-adapter, no-task-adapter,
no-relations, source specialists, frozen Round 671 flat models, persistence, native
physics proposals, from-scratch, zero-shot, action permutation, and simple controllers.
Uncertainty calibrates separately by body, task, horizon, and rollout mode. Both fresh
factorial axes must pass every conjunctive criterion. Decision use must be at least 10%,
success must exceed fallback by at least five percentage points, and constraint-violation
excess must remain zero.

Gate 5 passes 24/24. Certificate receipt:
`d82eca38f2bd13e71a6c69025e7db7136aea13480104a4ab2446596589ddd718`;
evidence identity:
`ac338f70d5cd2589c408a691bde9eb5f1ff226903d835ed0d726755599515561`.
No campaign model, normalization, external seed, target, training, progress change,
hardware dispatch, deployment approval, or physical execution occurs.

## Gate 6 development-tensor preflight result

Before any optimizer step, Gate 6 reconstructs and content-addresses development-only
tensors for ALOHA transfer-cube, DROID instruction-conditioned motion, and Panda
contact-push. The corpus contains exactly 254 episodes and 36,084 transitions. It emits
75 arrays covering the 32-token carrier, native next state, physics proposal, residual,
metadata, typed descriptors, task-static relations, robust development-only statistics,
and terminal-safe indices at horizons `1/2/5/10/25`.

The exact horizon counts are recomputed from episode/frame identity, so no rollout can
cross a terminal. Reconstructed next-state errors are at most `1.4901161193847656e-8`
for ALOHA, `5.960464477539063e-8` for wrapped-angle DROID, and exactly zero for Panda.
A disposable model probe has finite loss `0.6789808869361877`, 63 finite gradient
tensors, an exact SafeTensors checkpoint round trip, deterministic sample order, and
zero optimizer steps.

Independent verification recomputes all artifact hashes, shapes, dtypes, finiteness,
masks, padding, horizon counts, terminal identities, reconstruction, normalization
scope, model probes, and custody boundaries. Full replay is deterministic; source-hash
and expected-count mutations fail before output. Gate 6 preflight passes 23/23.
Manifest receipt:
`03d39e9f401b3a6b7554a17d126da4a26229b4a56e12989475b3a7714669845c`;
evidence identity:
`486d7dab21eb141f11a421d483d8beb7f0760494ab36a3aa899a0bab97319837`.
No campaign training, external seed, protected target, authority, or progress change
occurs. The exact training runner must now be implemented, zero-step audited, and
hash-bound into a one-use authorization before optimizer step one.

Gate 6 next freezes the causal meaning of multi-horizon training before optimizer code
is written. An index pair is inclusive and expands to the contiguous declared action
sequence. Teacher-forced rollouts may use the corresponding observed intermediate state
and are explicitly labelled nonautonomous. Closed-loop rollouts receive the observed
state only at step zero; every later state and physics proposal depend on the previous
prediction, while the corresponding recorded action remains an allowed intervention.
Targets enter losses only and cannot become state, goal, or physics-proposal inputs.

The compiler enumerates 170,768 sequences and 1,370,764 transition uses per rollout
mode across all tasks and horizons. It confirms zero true intermediate-state inputs in
closed-loop mode, dynamic Panda proposals after step zero, wrapped DROID composition,
and persistent ALOHA proposals. Independent verification passes 17/17, including a
mutation that attempts to inject true future state into closed-loop inputs. Semantics
receipt: `83e9d496b667005550a7b36206dd78482837d302e72dbb10ecb7f2785206b432`;
evidence identity:
`1e56f8d1f56f8db744cd07392e7d3c2bf6d65cf5a16b7c1f08521e7fc967ceb9`.
Optimizer steps remain zero and progress remains 97.34%.

The executable causal training core now loads only the content-addressed development
tensors, realizes the exact 35/25/20/12/8 horizon and 60/40 rollout-mode weights for
each source, and samples deterministic episode blocks. It normalizes only valid tokens,
recomputes body-native proposals from the current rollout state, composes bounded native
residuals, wraps DROID angles, propagates Panda contact probability, and implements the
state-only, one-step, no-body, no-task, no-relation, and specialist switches.

Zero-step verification covers all three tasks, both modes, horizon 25, every neural
variant, equal-source scheduling, seed behavior, parameter inventory, dynamic Panda
proposal dependence, DROID wrapping, finite backward gradients, immutable weights after
backward, and exact SafeTensors restoration. The first audit correctly rejected an
ALOHA-derived expectation of 63 gradient tensors; Panda contact activates two additional
contact-head tensors, so the corrected zero-step expectation is 65. The complete core
audit passes 19/19 and independent replay/substitution verification passes 8/8.
Runner-preflight receipt:
`4ce71d382bc02bcc7df0696059193a956dbf31c973837490131478d527b03882`;
evidence identity:
`78be638801370af452de083673eaceb67cb2ae53eddc0949dab550e08a1e86c5`.
No optimizer was constructed, no weight or checkpoint was persisted, and training remains
unopened. The positive-step optimizer/checkpoint/resume layer will be a separately bound
source so this audited causal core remains immutable.

## Gate 6 execution result — failed after one positive step; no retry

The positive-step execution layer freezes AdamW, warmup/cosine scheduling, gradient
clipping, canonical JSONL metrics, SafeTensors model/optimizer state, atomic 500-step
checkpoints, planned-boundary-only resume, fixed outputs, and a central one-use
authorization registry. Zero-step execution checks pass 16/16 and independent replay
passes 8/8. The complete eleven-run, 38,000-step authorization passes 23/23 before any
consumption; authorization ID:
`45648e6b9c72b2728980604efec40f93c50188399547f5cddeb4f2e0bf4c0e27`.

The first run consumes `primary-member-1`. Optimizer step 1 completes on ALOHA with
finite loss `52.11527633666992`, gradient norm `462.09454345703125`, learning rate
`1.5e-6`, and parameter digest
`2c669c188b740587dc44d46c5c5b6437389748971c69af418357303eb2dae95f`,
which differs from the recomputed initialized digest. During step 2, GPU backward
rejects an in-place version mismatch before `optimizer.step()`. Exactly one positive
step therefore occurred; no checkpoint or terminal result exists.

The preregistered no-retry rule makes this run and Round 672 final. The remaining ten
authorized runs are forbidden rather than used to assemble an incomplete or selectively
repaired campaign. Failure intake and independent verification pass 15/15. Failure
receipt: `7bbcf593d33d0da57fd50b390c9f2a97d2278f311feb3abb2c4af02f690e9f4e`;
evidence identity:
`400d4b41d97880c944ce467d6d8d671147531caf79619741a9586880fd8e0428`.
No protected target, external seed, hardware dispatch, deployment, or physical authority
was opened. Progress remains 97.34%. A new round is required for any correction.
