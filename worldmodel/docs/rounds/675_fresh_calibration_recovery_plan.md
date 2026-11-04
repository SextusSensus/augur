# Round 675 — Fresh calibration recovery after the consumed-role failure

Status: active before source selection or new campaign authorization  
Predecessor: Round 674 final calibration-open failure evidence
`716edeec52eeb4d56fc05de17acfe91950da6b80273e0cfe42e28597c2553466`

## Non-negotiable boundary

Round 674 is not retried. Its consumed development-calibration role is never reopened,
relabelled, or used to fit thresholds. The dtype correction may be tested against public
commitments, but it cannot retroactively authorize calibration or rescue the rejected
campaign.

## Recovery requirement

A statistically clean claim requires a newly committed calibration population whose
targets were not opened during Rounds 671–674. The population, source revisions,
episode identifiers, input/target commitments, loader semantics, and role assignments
must freeze before any fresh model initialization or optimizer step. Existing protected
test roles cannot be repurposed as calibration.

## Gates

1. Inventory candidate nonvisual physical-transition sources and prove license,
   provenance, native state/action semantics, episode boundaries, and target custody.
2. Commit fresh development-train, calibration, within-domain test, stress, and decision
   roles before values or targets open. Calibration and test episodes must be disjoint.
3. Correct commitment verification to hash original source dtype before any tensor
   narrowing. Prove float64 commitment parity and only then cast a separate working copy.
4. Rebuild all tensors and train a fresh three-member ensemble plus frozen ablations and
   specialists. Round 673 checkpoints may be diagnostic baselines only, never
   initialization.
5. Freeze a new evaluator and one-use calibration authorization; independently prove
   alternate-output rejection, original-dtype commitment checks, and zero-open state.
6. Execute calibration once, followed by protected evaluation in the frozen order.
7. Issue an atomic pass/reject verdict. Hardware, deployment, and physical authority
   remain separate.

## Why fresh training is required

Committing a new calibration population after seeing the current trained system would
make role selection post hoc. Freezing roles first and then training a new campaign
restores the intended separation between fitting, calibration, and final evaluation.

Product progress remains 97.34%. Training success from Round 673 is retained as
engineering evidence, but learned physical reasoning and decision competence remain
unestablished.

## Gate 1 source freeze

The pre-value source policy is now frozen in
`specs/round675_fresh_source_selection.json` and explained in
`docs/rounds/675_maniskill_fresh_source_freeze.md`. It selects the immutable ManiSkill
`v3.0.1` release and commits `PickCube-v1`, `PushCube-v1`, and
`PegInsertionSide-v1`, with deterministic outcome-blind role ranks before download.
No trajectory values have been opened. The next admissible operation is the audited
download and metadata/schema inventory; quotas may not be changed in response to it.

Gate 2 subsequently downloaded only the immutable dataset revision and committed its
archive hashes. Metadata identified the shared `motionplanning` / `obs_mode=none` /
`pd_joint_pos` family with 1,000 episodes per task. The predeclared rank rule committed
all five roles before any HDF5 array opened. Verification passes 37/37 with evidence ID
`7c546c05b9d70e7245f048714efead14fc536f694a14631cf23897b5db2893e8`.
The next admissible gate is native-dtype HDF5 schema and commitment audit, restricted to
development-train arrays while protected role values remain closed.

Gates 3–5 now complete that train-only audit (193/193), structured four-node relational
tensorization (47/47), and graph-native 498,624-parameter architecture preflight
(15/15). Protected open count remains zero. Before any optimizer step, Round 675 must
still freeze development-train normalization, physics-aware objectives, rollout
horizons, member/ablation seeds, checkpoint cadence, finite budgets, and one-shot
training authorization. Round 673 parameters remain forbidden as initialization.

Gates 6–7 now freeze and verify train-only normalization (14/14) and the mathematical
physics objective (13/13). The objective uses the official default 20 Hz control rate,
quaternion sign/topology handling, finite-difference kinematics, static physical anchors,
uncertainty, continuation, and a non-authoritative interaction proxy. The remaining
pretraining boundary is rollout/sampling/schedule/seed/budget preregistration followed by
an independent zero-step authorization audit.

Gates 8–10 now freeze the 39,000-step campaign, pass deterministic rollout preflight
(16/16), and authorize ten runs with 37/37 checks. The three primary ensemble members
and state-only ablation have completed and each passes 15/15 artifact integrity checks:
21,000/39,000 steps and 4/10 runs are verified. Protected open count remains zero, and
the campaign must complete all remaining ablations and specialists before calibration.

Gate 10 is now complete. All ten runs and all 39,000 optimizer steps pass the 60/60
aggregate campaign audit with evidence ID
`1136f0c756daa3f58065b4e897b88fed130a82fc031c44ae08d528221b64c659`.
The next admissible operation is to freeze a new evaluator against these exact terminal
checkpoints, prove original-dtype protected custody, and create a single-use calibration
authorization. Training success is not a learned-capability verdict.
