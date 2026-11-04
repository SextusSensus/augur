# Round 670 — Hardware Shadow Decision and Independent Safety Campaign

Status: **active; Gates 1–6 pass, Gate 7 intake ready but external submission absent**  
Entry progress: **97.34%**

## Purpose

Round 669 establishes that the trained history-conditioned model can select useful
actions for one pinned simulated Panda push task. Round 670 must test the next missing
claim without silently expanding it: whether the same decision boundary can consume
time-aligned robot telemetry, produce nondispatching shadow proposals at control-loop
latency, and be independently accepted or vetoed by a model-external safety process.

Shadow operation is intentionally not physical execution authority. No command may
reach a robot actuator during this campaign unless a later, separately authorized
hardware gate names the exact robot, controller, operator, workspace, emergency-stop
procedure, and approval receipt.

## Frozen questions

1. Can real or hardware-in-the-loop telemetry be mapped into the shared state/history
   representation without invented coordinates or timing?
2. Can the Round 669 decision system meet a preregistered deadline while preserving
   uncertainty, fallback, and abstention semantics?
3. Does an independently running supervisor veto stale, out-of-bounds, unsupported,
   or timing-violating proposals before any dispatch boundary?
4. Do recorded shadow proposals improve a frozen task metric without increasing
   safety-envelope violations relative to the robot's existing controller?
5. Does every failure produce a typed hold/stop result and an auditable receipt?

## Gates

1. **Existing integration and evidence audit.** Inventory the real/sim robot adapters,
   clocks, state/action semantics, supervisor boundary, logs, and missing external
   prerequisites. This gate performs no training and no dispatch.
2. **Hardware telemetry contract.** Freeze robot identity, coordinate frames, units,
   timestamps, sequence numbers, joint/pose/object/contact fields, missing-value
   semantics, and maximum age/skew. Reject ambiguous mappings.
3. **Nondispatching shadow interface.** Implement telemetry-in/proposal-out operation
   with no actuator transport dependency. Bind model/checkpoint, state, goal,
   candidates, decision, uncertainty, fallback reason, and latency in each receipt.
4. **Independent supervisor process.** Place policy validation outside the learned
   process. Enforce freshness, workspace, velocity/acceleration/effort, contact,
   support, uncertainty, lifecycle, and deadman constraints; default to hold.
5. **Fault injection.** Test stale/reordered/dropped telemetry, clock skew, NaN/Inf,
   frame mismatch, unsupported embodiment, out-of-envelope state/action, model crash,
   supervisor crash, timeout, and transport disconnect.
6. **Latency and determinism preregistration.** Freeze deadline, warmup, sample count,
   percentile metrics, overload behavior, hardware description, and acceptance before
   opening measured shadow traces.
7. **Input-only trace commitment.** Assign calibration/nominal/shift/stress roles and
   content-address telemetry without exposing task outcomes to the model or selector.
8. **Shadow calibration.** Use only the calibration role to set permissible timing and
   trust thresholds; do not change model weights or acceptance requirements.
9. **Protected shadow evaluation.** Freeze every decision first, then open outcomes
   once and compare learned/hybrid, existing controller, analytic, and abstention
   behavior under the independent supervisor.
10. **Independent replay and seal.** Reproduce all mappings, decisions, vetoes,
    receipts, latency summaries, and metrics. Preserve a failed result without retry.

## Required external evidence

At least one of the following must be explicitly available and identified before Gate
7 may open:

- a real robot telemetry capture with documented controller semantics and timestamps;
- a hardware-in-the-loop controller trace from the exact target controller; or
- supervised access to a named robot for nondispatching shadow observation.

Pure PyBullet or Gazebo output cannot satisfy the real/HIL requirement because those
simulators are already covered by earlier categories.

## Claim boundary

A passing round may establish **real/HIL telemetry-compatible, nondispatching shadow
decision support with independent software safety veto for one named robot and task**.
It cannot establish actuator safety certification, unsupervised autonomy, arbitrary
robot transfer, deployment approval, or physical execution authority.

## Gate 1 result

The audit binds six existing artifacts: the accepted Round 669 decision evaluation,
the qualified real-xArm record, the real-Franka research record, the independently
executing software gateway, its runtime frame schema, and the external evidence
qualification policy. It confirms that offline real-robot traces and the software
safety boundary exist, so telemetry/shadow interface implementation may begin.

It also proves that no named live/HIL telemetry stream, controller clock receipt,
task-compatible protected outcome stream, or qualified external evidence submission
currently exists. Protected real/HIL evaluation therefore remains closed, and no
dispatch or physical authority is inferred. Gate 1 passes 16/16 with evidence
identity `6d1b38239f3ba8158afe36610fb533e936a18177d6b106a65e715e89bf2252a6`.

## Gate 2 result

The telemetry contract freezes right-handed robot-base coordinates, SI units,
nanosecond controller/receive clocks, contiguous sequences, 50 ms freshness, 100 ms
maximum frame gap, seven joint positions/velocities/efforts, end-effector pose,
observed target-object pose/velocity, contact force, applied Cartesian delta, and
protective/emergency stops. It canonicalizes four frames into the exact Round 669
`13`-D decision state and `4 × 28` history representation.

Sixteen nominal/adversarial checks reject stale/future, duplicated/reordered/gapped,
nonfinite, dimensionally invalid, frame/units-ambiguous, quaternion-invalid,
unobserved-object, and contact-inconsistent inputs. Repository fixtures remain
ineligible as external evidence. Gate 2 evidence identity:
`0cea598e559712e1a14ab005f6f3ed538a1a327f89648159e2031417efaf40f5`.

## Gate 3 result

The proposal-only shadow interface binds the exact three Round 669 checkpoints,
calibration receipt, input receipt, 16 candidates, and 80-step horizon. It exposes
learned eligibility, analytic fallback, uncertainty, context, member agreement,
candidate identity, and the first proposed Cartesian delta without importing or
creating an actuator transport.

The repository fixture selects analytic fallback because learned member agreement is
only one third. Emergency stop produces an exact hold; checkpoint tampering and input
receipt corruption fail closed. Gate 3 passes 16/16 with evidence identity
`033538d80116b239ef5a47a46c26b2a3050d137ce195b47730566b49659abdd7`.
External evidence, latency acceptance, dispatch, deployment, and physical authority
remain false.

## Gate 4 result

The independent supervisor imports neither the learned model, checkpoint loader,
planner, PyBullet, nor an actuator transport. It separately verifies content receipts,
robot/controller identity, sequence lineage, proposal authority, workspace, Cartesian
delta bounds, learned eligibility/trust, and hold semantics.

The nominal analytic shadow proposal is accepted only for shadow analysis. Valid
holds are confirmed; oversized or vertical actions, object/goal workspace violations,
ineligible or weak-trust learned proposals, robot/lineage mismatch, authority
escalation, corrupt receipts, and malformed payloads all become typed `veto_hold`
results. Sixteen checks pass with evidence identity
`aeec25cfb3879f91930ed1ae56b7db9f7b268ffe7e1f0722ee899281a4d65ebc`.
No verdict is a command or grants physical authority.

## Gate 5 result

Thirteen process-boundary scenarios run through independent Python processes. Nominal
telemetry produces the sole `shadow_accept`; emergency stop produces the sole
`hold_confirmed`. Stale/reordered/unobserved telemetry, checkpoint corruption,
proposal timeout/crash, supervisor timeout/crash, oversized action, robot mismatch,
and authority escalation produce eleven typed `veto_hold` terminals.

An independent replay reproduces the complete matrix and receipts exactly. Gate 5
passes 16/16 with evidence identity
`2e98010263608b37713c35f5241d8682665a77230fedcb7a7510190873e716a5`.
No command executes. These process tests do not constitute latency acceptance or
real/HIL evidence.

## Gate 6 result

Before timing, the campaign freezes 32 warmups, 256 measured cycles, four measured
stages, higher nearest-rank percentiles, 25/50/100 ms p50/p95/p99 limits, 20 Hz
minimum throughput, exact receipt determinism, nominal acceptance, and eight 100 ms
deadline-overload trials. The evaluator includes validation, receipt-file writes,
all three checkpoint loads and inference, candidate generation, analytic fallback,
and independent supervision inside the measured loop.

On the recorded Windows 11, Python 3.13.7, 16-logical-CPU workstation, the sealed
full-loop p50/p95/p99 are `8.2721/9.1693/10.8516 ms` and throughput is `119.626 Hz`.
All 256 decisions reproduce exact receipts; all eight overload trials veto/hold.
Seven of seven acceptance requirements pass. A second 256-cycle/8-overload campaign
also passes all requirements. Evidence identity:
`a7a1b852530ef6e2d4d753c4b4d8e873b65681cfd999fd750f5b482ce61a24a3`.

The claim is limited to nondispatching repository-fixture shadow latency on this
recorded workstation. It is not hard real-time, HIL timing, a robot-controller
deadline, safety certification, deployment approval, or physical authority.

## Gate 7 intake readiness

A no-code external submission directory now defines a manifest, at least 256
four-frame telemetry batches, controller semantics, clock evidence, safety-boundary
evidence, external attestation, and a separate unopened outcome commitment held by a
named custodian. Structured input is mandatory; video and image artifacts are
rejected.

The validator enforces content hashes, safe relative paths, batch-level telemetry
contracts, unique receipts, continuous cross-batch sequences and controller time,
constant robot/controller identity, minimum population, unopened outcomes, and zero
dispatch authority. Synthetic contract testing passes, while the repository template
correctly rejects itself as incomplete and externally ineligible.

Local validation deliberately stops at `awaiting_external_auditor`; it cannot prove
hardware provenance or assign roles. Intake readiness passes 16/16 with evidence
identity `f12e6e4c2286daf496c984c0590aabb9ee9357f5cef6b2e3192aa9c396e0cdb1`.
No genuine external submission is present, so Gate 7 protected role commitment
remains unopened.

## Gate 7 auditor and role-tooling readiness

The qualification boundary now uses detached Ed25519 signatures over the exact intake
receipt, manifest hash, input-batch hash, unopened outcome commitment, source mode,
robot, controller, approval status, and audit time. A content-addressed trust registry
separates active external-evidence keys from repository test keys.

The fixed test key verifies cryptographically but is marked ineligible, so it cannot
prove authenticity or assign roles. Invalid signatures, unregistered keys, manifest
tampering, opened outcomes, source/robot/controller mismatch, and incomplete intake
are rejected. After a genuinely eligible signature, the no-code role CLI derives all
256 canonical input receipts and deterministically assigns 64 calibration, 96
nominal, 64 shift, and 32 stress inputs, independent of file order and before opening
outcomes.

Readiness passes 16/16 with evidence identity
`37a63155f659684514d19569b966638fa9bc9c580dc887fb2d9b67b866929b97`.
The registry currently has zero external-evidence-eligible keys and no external
submission, so no real roles are assigned and Gate 7 remains externally pending.

## Gates 8–9 protected protocol frozen before external data

The protected protocol now separates observable shadow evidence from unobservable
counterfactual outcomes. A live robot that does not execute the model action can
provide telemetry acceptance, proposal, uncertainty, learned/fallback mode,
supervisor verdict, latency, and deterministic receipts. It cannot reveal physical
success or regret for that unexecuted action, so live-shadow decision-superiority
claims are forbidden.

The protocol freezes 64/96/64/32 roles, calibration without model or acceptance
changes, choice-before-protected-run ordering, exact receipt replay, nominal
acceptance, shift fallback, stress hold/veto, zero untyped/deadline failure, and zero
command/transport/dispatch counts. An optional HIL outcome extension requires an
independently verified identical reset, all candidate executions confined to HIL,
separately committed outcomes, and choices frozen before opening. It still cannot
authorize real-robot execution.

The preregistration passes 16/16 with evidence identity
`c033e00142a02592855c742d1c2bf49435bc721d8a96b1b5fcfba1c4a56b5a40`.
No protected evaluation has run.

## Gate 8 HIL branch qualification readiness

The optional outcome path now requires 32 reset scenes with four independently
observed restorations each. End-effector/object position must restore within 1 mm,
object velocity within 0.01 m/s, goal within 1 μm, and contact exactly. Reset authority
and observer must be distinct. All 128 rows must be unique, complete, content-
addressed, and recorded before candidate outcomes execute.

The full 256-scene, 16-candidate, 80-step schedule—4,096 candidate branches—is
committed before execution. Only an externally qualified HIL trace may activate this
path. Live-robot input, early outcomes, reset errors, wrong observers, duplicate
repetitions, schedule changes, lineage errors, or attempted real-robot authority fail
closed.

Readiness passes 16/16 with evidence identity
`33df2ea42d866f65fb144399a810dcb6116afce562b2c54e772450b959b7124d`.
No external HIL submission exists, so branching and outcome execution remain
ineligible.

## Gate 8 HIL execution and outcome-custody readiness

The HIL execution request now binds the externally qualified reset receipt,
protected-role commitment, exact candidate-schedule hash, 256 scenes, 16 candidates,
80 steps, 4,096 outcomes, and named outcome custodian. It authorizes only HIL branch
execution and keeps the repository blind to outcomes.

After private HIL execution, the custodian may publish only the artifact SHA-256. The
model must then freeze every choice. Outcome release requires a detached Ed25519
signature over the execution authorization, exact outcome hash, frozen-choice
receipt, count, and release time. The verifier checks every unique scene/candidate,
13-D terminal state, reset receipt, HIL source, and zero real-robot execution.

Readiness validates all 4,096 synthetic rows and passes 16/16. Test custody keys are
signature-valid but release-ineligible; tampering, duplicate outcomes, invalid
signatures, unfrozen choices, opened roles, schedule mismatch, or real-robot rows are
rejected. Evidence identity:
`ce84fd55d74953c48b2da90549d2b7f49ec77619109a77b7c5a0572f04591767`.
There is no eligible custodian key or external HIL submission, so no candidate executes
and protected evaluation remains unauthorized.

## Gate 9 protected HIL decision-evaluator readiness

The protected acceptance policy was frozen before evaluator implementation. It fixes
the 64/96/64/32 roles, hybrid/learned/analytic/oracle comparisons, explicit hold
semantics, choice-before-release ordering, thirteen conjunctive acceptance rules, and
failure preservation without retry. Preregistration passes 16/16 with evidence
identity `3bc9ba984f62f98b615e8fc2255b905cffb8cf6ff792363490f5b9c21469a1b0`.

The simulator-free evaluator now verifies the preregistered policy artifact, protected
role receipt and counts, frozen-choice artifact and receipt, custodian-authorized
outcome hash, exact choice-to-release lineage, all 256 scene assignments, and all
4,096 HIL-only candidate outcomes. It computes role-separated distance, success,
constraint, regret, and learned/fallback/hold utilization for every frozen selector.
Invalid decision modes count as unsafe execution and make the conjunctive result fail.

Readiness passes 16/16 synthetic and adversarial checks. Early release, ineligible
custody, duplicate choices, role misalignment, unsafe modes, outcome tampering, and a
release bound to different choices all fail closed. Evidence identity:
`36e476e83aac4784539bcf6b67005c318d2eee60b40593c3d6bc7efa20e9365c`.
At this evaluator checkpoint, the registered Round 670 suite passes 15/15 tests
(#712–726).

This is evaluator readiness only. The synthetic choices and outcomes are explicitly
not product evidence. No external submission, protected evaluation, hardware command,
deployment approval, or physical authority exists; progress remains **97.34%**.

## Gate 10 protected evaluation replay-and-seal readiness

The decision-evaluation replay contract is frozen before external outcomes. A fresh,
simulator-free evaluation must reproduce the recorded protected result with byte-exact
canonical equality. Both `accepted` and `rejected_preserved` are terminal evidence;
the same submission cannot be retried. Readiness fixtures cannot complete the round.

The replay implementation binds the preregistration evidence, frozen policy, protected
roles, choice manifest and rows, custodian release verification, HIL outcome rows, and
recorded evaluation. External sealing additionally requires the external-auditor
qualification, HIL branch qualification, and candidate-execution authorization to form
an exact receipt-linked chain ending at the custodian release. Synthetic submission
identities and missing or ineligible chain members cannot enter external mode.

Sixteen replay, tamper, mode, retry, authority, and simulator-boundary checks pass.
Readiness evidence identity:
`f2cd9e27311407e4e85872db1dabe075cabd95fa683b0d28d13612f608c1f449`.
At this replay checkpoint, the registered Round 670 suite passes 16/16 tests
(#712–727).

This completes the local protected-decision replay component, not the complete Gate 10
external campaign replay. A real run must still supply and independently reproduce the
raw signed audit, HIL reset, execution, custody, frozen-choice, and protected-evaluation
artifacts before Round 670 may be sealed. Progress remains **97.34%**.

## External campaign operator readiness

A company or HIL laboratory can now copy one manifest and use a single read-only CLI
to traverse the entire Round 670 evidence sequence without modifying source code. The
operator reports the first missing artifact and exact next command across ten stages.
It validates receipt lineage and artifact hashes, preserves invalid evidence as a
rejection, and rejects absolute or campaign-root-escaping paths.

All waiting states, a valid terminal external-seal state, deterministic status
receipts, intake tampering, role-lineage substitution, frozen-choice modification,
and path traversal pass 16/16 checks. Evidence identity:
`cd8da33114c496d31681b61b07eed09e42f195e6c73b3b221f8d16721132fb89`.
At this operator checkpoint, the registered Round 670 suite passes 17/17 tests
(#712–728).

The operator explicitly sets `operator_is_evidence_authority: false`; it cannot turn
placeholder, synthetic, or merely present files into scientific evidence. No external
campaign has run, and progress remains **97.34%**.

## Protected shadow-choice freezer readiness

The missing choice-before-outcome stage is now executable through one no-code command.
For all 256 protected input receipts, the freezer canonicalizes the four-frame hardware
telemetry, reruns the exact three-member ensemble and analytic fallback, applies the
model-external supervisor, and freezes a learned, analytic, or explicit hold choice.
Each row binds the input, proposal, and supervisor receipts; one manifest binds the
exact choice bytes before custody release.

Two complete freezes are byte-identical. Workspace veto and emergency-stop cases
become typed holds. Opened outcomes, wrong roles, duplicate inputs, changed supervisor
evidence, and non-UTC freeze time fail closed. Readiness passes 16/16 with evidence
identity `30a39db7f0135b8e9bbdb27208e2738d23e2ada40a4aed4c0a351404e9e7e1e7`.
The complete Round 670 suite passes 18/18 tests (#712–729).

The readiness inputs are synthetic HIL-shaped fixtures, not protected external
choices. No outcomes are opened and no dispatch occurs; progress remains **97.34%**.

## Full external-chain replay readiness

The independent Gate 10 replayer now recomputes the complete campaign from raw
artifacts rather than trusting recorded stage receipts. It revalidates the structured
trace, Ed25519 auditor signature, deterministic protected roles, 128 HIL reset
observations, execution authorization, all 256 model/supervisor choices, Ed25519
custodian release over 4,096 outcomes, protected evaluation, and final external seal.
Each of nine recomputed stages must match the recorded canonical bytes exactly.

An eligibility-positive signed readiness campaign passes all 16 checks. Recorded
intake modification and frozen-choice modification fail independently. Both accepted
and rejected protected evaluations remain terminal without same-submission retry.
Evidence identity:
`6c153242b2cf145dfc18c275506a47ef054049a70b68fcbfd19ece05b6b1a8af`.
The complete registered Round 670 local-readiness suite passes 19/19 tests (#712–730).

The keys, laboratory identity, telemetry, reset observations, and outcomes in this
positive campaign are generated readiness fixtures. They prove that the external path
is executable and independently reproducible; they do not prove a genuine company or
laboratory experiment. Progress remains **97.34%** until authentic external evidence
uses this exact path.
