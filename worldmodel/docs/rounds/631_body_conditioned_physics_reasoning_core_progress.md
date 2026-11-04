# Round 631 Body-Conditioned Physics-Reasoning Core Progress

Status: sealed; 10/10 gates pass  
Actual training: unchanged at 2%  
Physical execution authority: false

## Gate 1 — canonical variable-body contract — passed

- A framework-independent tensorizer maps variable structured scenes into fixed
  capacities of 16 bodies, 64 relations, 32 joints, 32 contacts, 32 action channels,
  and 16 goal channels without changing model code.
- Body tensors carry position, canonical quaternion, linear/angular velocity, mass,
  symmetric positive-definite inertia, and geometry summary. Separate typed indices
  and masks preserve bodies, relations, joints, contacts, goals, and capabilities.
- Arm and mobile-manipulator fixtures produce materially different valid populations
  in the same tensor shapes. Every padded feature is exactly zero and every valid
  count is recovered exactly from its mask.
- Identity binds protocol, embodiment, capability manifest, state receipt, session,
  epoch, timestamp, frame, and exact physical units into the tensor receipt.
- Twelve checks pass. Nonfinite mass, non-positive-definite inertia, unnormalized
  quaternion, missing-body references, a nonzero masked action, invalid identity, and
  capacity overflow are all refused before tensor output.
- Evidence identity:
  `5574b098934a8bd35f559323bb607fe0cac4a10eaed5b703d8171ee4e2037c39`.

No dataset rows were consumed, no backward call occurred, and no optimizer step was
taken. This gate proves a shared representation contract, not learned intelligence.

## Gate 2 — identity and lineage isolation — passed

- A causal scene-sequence constructor stacks the full tensor contract along a time
  axis only when protocol, embodiment, capability manifest, session, epoch, frame,
  and physical units match exactly.
- State receipts must be unique and simulator timestamps must increase strictly.
  The sequence receipt binds all seven identity fields, every state receipt, every
  timestamp, tensor name, dtype, shape, and byte payload.
- A valid three-state episode preserves body shape `[3,16,24]` and action shape
  `[3,32]`. Sixteen checks pass.
- Cross-protocol, cross-embodiment, cross-capability, cross-session, cross-epoch,
  cross-frame, cross-unit, replayed-receipt, stale-time, duplicate-time, and empty
  sequence attacks are all refused.
- Evidence identity:
  `caf96392d780b2e34aab34ed6e5a315477730f82e6e50108a237c67aa8e95dc4`.

## Gate 3 — mask and permutation semantics — passed

- The real 893,476-parameter PyTorch graph core uses typed body embeddings and
  masked sum aggregation over relation, joint, and contact edges.
- Body permutations produce the corresponding permutation of next-state,
  uncertainty, and contact outputs. Relation and joint ordering leave body/global
  outputs unchanged; contact logits follow the contact permutation.
- Arbitrary values, types, and valid references inserted only into padded relation,
  joint, and contact slots are observationally inert. Every masked output is exactly
  zero, and independently initialized models with the same seed replay exactly.
- Fourteen checks pass at absolute tolerance `1e-6`. Evidence identity:
  `197fd6495444d1a88cf0240219c92e7e41f8d29a55bcf237c1cef04abbdd6aa1`.

## Gate 4 — physics-conditioned transition — passed

- The analytic next-body proposal is a mandatory explicit input. The graph predicts
  a 12-dimensional correction bounded by position `0.25 m`, rotation `0.5 rad`,
  linear velocity `1.0 m/s`, and angular velocity `2.0 rad/s`.
- Rotation-vector corrections compose with analytic quaternions and renormalize them;
  all valid output quaternions remain unit length within `1e-6`.
- Zeroing only the learned residual head reproduces the analytic proposal exactly.
  Shifting that proposal propagates exactly, while changing a valid action changes
  the ordinary initialized-model consequence.
- Sixteen shape, bound, reduction, conditioning, finite-output, malformed proposal,
  and graph-reference checks pass. Evidence identity:
  `94ded6662975697290f722c8c76b95720a15c1299ad40313b5071bfcd87da7f7`.

## Gate 5 — causal event and uncertainty heads — passed

- Three independently seeded members expose unique epistemic identities `[1,2,3]`.
  The distribution retains every member state rather than collapsing disagreement.
- Aleatoric scale and epistemic standard deviation remain separate tensors. Contact
  mode, body contact, constraint violation, and feasibility are separate normalized
  or bounded probability heads; there is deliberately no scalar confidence field.
- A contact-gap/impulse intervention changes the contact-event distribution. Duplicate
  member identity, fewer than three members, and any nonfinite member output fail
  closed. Eighteen checks pass. Evidence identity:
  `5ded431113e6a0dd9f5508b971696d6cb4693345e9cdfcb0561cba2e4425c368`.

## Gate 6 — counterfactual rollout — passed

- Eight distinct typed actions branch from one immutable parent state and recur for
  eight steps in a vectorized graph rollout.
- Every one of the 64 branch-step consequences receives a unique SHA-256 receipt
  binding its parent, action, step, predicted-state bytes, analytic-provider identity,
  and epistemic members. Exact state and receipt replay pass.
- Final branch positions separate by `1.08590 m`. Too few actions, too short a
  horizon, duplicate actions, nonzero masked channels, and an invalid analytic
  provider identity are refused. Eighteen checks pass. Evidence identity:
  `b768452a1a2e2cc2e7f36d7f652934d54e5fac4c39a1ca0c99e5d8cb217bb23c`.

## Gate 7 — embodied action scoring — passed

- The scorer uses terminal member values, minimum member feasibility, maximum
  constraint probability, epistemic disagreement, and aleatoric scale to rank all
  eight causal branches.
- Its only selected-proposal fields are candidate identity, action receipt, and
  terminal branch receipt. It returns no raw torque, velocity, or gripper values and
  grants no execution authority.
- Candidate 2 ranks first; marking it unsupported selects candidate 4 instead. All
  unsupported candidates or a strict unmet feasibility threshold cause explicit
  abstention. A goal intervention changes scores.
- Fifteen checks pass, including tampered-receipt, duplicate-candidate, and invalid-
  policy refusals. Evidence identity:
  `85080267eb6f5796c60c07e2891a57c0177ed6842c8d5f7f9baa429a2ff6297c`.

## Gate 8 — scientific reductions and proper-frame transformation — passed

- Learned geometric features are canonicalized using the valid-body centroid and a
  permutation-invariant quaternion consensus frame. Dimensioned position, rotation,
  linear-velocity, and angular-velocity corrections are rotated back into the
  declared world frame before physics composition.
- The ordinary initialized learned model remains equivariant after a `0.73 rad`
  proper 3D rotation and `[1.25,-0.75,0.4] m` translation. Next position,
  orientation, linear velocity, angular velocity, and all four residual-vector
  families transform correctly within absolute tolerance `2e-5`; event, value,
  feasibility, and canonical uncertainty outputs remain invariant.
- Exact zero-correction free-motion and object-impulse reductions pass. Typed-action,
  articulated-joint, and support/contact interventions change their corresponding
  consequences, while masked edge values remain inert.
- Twenty checks pass with no backward call, optimizer step, training row, or physical
  execution authority. Evidence identity:
  `17e831380ac59e7f533684b8b8c723692d5aaa891da3eb50e59b5291dd317d08`.

## Gate 9 — no-code real-PyTorch training binding — passed

- A user-editable JSON job selects `body-conditioned-physics-graph-core`, its fixed
  capacities, loss families, AdamW configuration, deterministic initialization, and
  SafeTensors serialization. The CLI requires only `--job` and `--output`; selecting
  the model requires no Python or mathematical code edits.
- The job constructs the real 893,476-parameter PyTorch graph core and serializes 123
  initialized state tensors. Two relocated builds and the persistent package are
  byte-identical; the checkpoint identity is
  `79a80413135406f58de2572e19300024e58bcfb80565a143d3c6504106871b03`.
- A synthetic two-scene conformance probe executes one forward and one backward call
  across transition, event, uncertainty, value, and feasibility outputs. The loss and
  every parameter gradient are finite. It consumes zero user rows, takes zero
  optimizer steps, and executes zero training calls.
- Checkpoint tampering and altered family, capacity, analytic requirement,
  serialization, optimizer, authority, path, or output state all fail closed.
  Nineteen checks pass. Evidence identity:
  `b1dce26d86b6cf2d5ab6be588303b3d90c30b91461f7ce1b3d64db2b0b9ffd0d`.

## Remaining gates

## Gate 10 — packaging and regression — passed

- The complete Python `src` package, configuration-only CLI, and example job install
  through CMake. Five critical Round 631 files are byte-identical between source and
  install, and deterministic source/installed inference produces the same SHA-256
  output identity `48388c4cc3c1965e58cce6502ac90890b0c1c77bfee0a91325c97727cd3d97d6`.
- All nine prior gate identities and 148/148 focused checks are recomputed. Model-
  package and scene-identity tampering fail closed, and the Round 630 seal identity is
  preserved exactly.
- Python strict compilation and the full warning-as-error native build pass. The
  complete registered regression passes 393/393 with zero failures in 171 seconds.
- Gate 10 evidence identity:
  `dcc0b74716528aa405f40954b39ffc9e1801e109706e19f9f098a65bd61b5d64`.

Round 631 proves an executable, trainable, non-visual body-conditioned reasoning
architecture and a self-service initialization path. It does not prove trained model
quality: actual training remains 2%, physical execution authority remains false, and
real-robot/HIL/generalization evidence remains open. Evidence-gated overall completion
increases from 92.37% to **92.70%** (public shorthand **93%**).
