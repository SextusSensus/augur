# Round 632 Portable Graph Dataset and Evaluation Progress

Status: sealed; 10/10 gates pass  
Actual training: unchanged at 2%  
Physical execution authority: false

## Gate 1 — transition-record contract — passed

- A versioned record binds role, causal group, episode, transition index, embodiment,
  capability manifest, session, epoch, frame, units, complete Round 631 pre/action and
  post scenes, a named analytic provider, finite `[16,13]` analytic proposal, and four
  typed event-target families into one location-independent SHA-256 receipt.
- Arm and mobile-manipulator records validate through the same code and shapes. Body
  identities and ordering persist across the transition, state receipts differ, and
  post time is strictly later.
- Receipt, embodiment, state replay, time, body ordering, analytic finite/quaternion/
  padding, event padding, provider, units, and role attacks fail closed. Twenty-two
  checks pass with zero training rows, backward calls, optimizer steps, or physical
  authority. Evidence identity:
  `5c12788f507d8d45915e9a8058b0147417762a7fbaee38e91e7c3f7bfcae3234`.

## Gate 2 — configuration-only company mapping — passed

- JSON maps company, embodiment, capability identity, frame, exact SI units, fixed
  capacities, typed taxonomies, bounded action channels, goal channels, frames, and
  required capabilities. Masks come only from explicit `enabled` declarations.
- The arm enables 3 action/3 goal channels; the mobile manipulator enables 5 action/4
  goal channels at materially different indices. Rebuilds and persistent packages are
  byte-identical.
- Rehashed mask tampering and capacity, unit, taxonomy, collision, contact-mode,
  unknown-semantic/frame, invalid-bound/tolerance, missing-capability, all-disabled,
  authority, path, and output attacks fail closed. Ten checks pass. Evidence identity:
  `6c4843b5df79c963c4a8d6e2ab7deb66e38e865cdef320df5c4d26db3f2facc1`.

## Gate 3 — portable JSONL ingestion — passed

- Eight canonical arm records—two each for train, validation, calibration, and
  test—bind mapping identity, canonical JSONL bytes, every record receipt, and role
  counts into a self-contained package.
- Independent rebuilds and the persistent package are byte-identical. Deleting the
  input JSONL and mapping and relocating the package preserves exact inspection.
- Rehashed record tampering, duplicate receipt, missing role, cross-embodiment data,
  undeclared action channel, blank row, and malformed JSON fail closed. Eleven checks
  pass with zero training. Dataset identity:
  `906d1dda67c0ab68d1094665b01d2a56a0b3c572644510b14d1d2bf951024d85`.
  Evidence identity:
  `901fba858f4900af6d3539c888520bc33c0263e6266dd3844344c28926742783`.

## Gate 4 — causal split isolation and continuity — passed

- Four separate train, validation, calibration, and test episodes each contain three
  ordered transitions, giving twelve records and eight non-vacuous state handoffs.
- Adjacent post/pre state receipts and timestamps match exactly, as do body, relation,
  joint, contact, type, index, and mask tensors. Action channels may change at the next
  decision without weakening physical-state continuity.
- Causal groups, episodes, sessions, and every state receipt are pairwise disjoint
  across roles. Cross-role key reuse, index gaps, receipt/time/state handoff breaks,
  and within-episode session changes fail closed even after each altered record is
  validly re-receipted and repackaged.
- Eleven checks pass. Evidence identity:
  `035e6a327b4eedc6e2b7fb32c09520ca3c57bbb2843e618e4101223d015d6760`.

## Gate 5 — analytic-target materialization — passed

- The twelve sequential records materialize into non-executable SafeTensors carrying
  analytic and measured `[12,16,13]` next states, exact `[12,16,12]` residual targets,
  residual-within-bound indicators, body/contact masks, and all four event families.
- Position, linear-velocity, and angular-velocity residuals are exact differences.
  Rotation targets use the shortest quaternion delta as a world-frame rotation vector;
  they reconstruct measured orientation and are invariant to quaternion sign.
- Targets remain exact and unclipped; the model-bound tensor records applicability
  separately. Padded residuals are zero and padded categorical labels use `-1` ignore
  indices.
- Independent SafeTensors builds are byte-identical. Checkpoint, rehashed metadata,
  and mixed analytic-provider attacks fail closed. Seventeen checks pass. Evidence:
  `a98b34e6a04e46e80f3b7c1267e671dcf11cabfbf513acc0a1ea9968ea80e321`.

## Gate 6 — graph batch collation — passed

- Every role receives its own three-row tensor namespace with the exact twenty graph
  inputs—including the analytic proposal—and seven target families. All twelve
  receipts occur once and role receipt sets are pairwise disjoint.
- Body, relation, joint, contact, analytic-next-state, residual, event, mask, index,
  action, goal, and duration shapes match the Round 631 contract. Padded bodies and
  residual targets remain exactly zero.
- Two rebuilds and the persistent 108-tensor SafeTensors package are byte-identical.
  Unknown role, checkpoint tamper, and cross-dataset target lineage fail closed.
  Fifteen checks pass. Evidence identity:
  `673b0f27687b56ffe52a3f31d1cc530a4f3a57791ccd825a2dd94a53e6a20845`.

## Gate 7 — zero-step supervised-loss conformance — passed

- The real 893,476-parameter graph executes a synthetic two-scene forward and one
  backward shape probe through position, sign-invariant orientation, linear/angular
  velocity, heteroscedastic residual, body-contact, contact-mode, constraint, and
  feasibility losses.
- All ten reported loss values and all 115 participating parameter gradients are
  finite. The value head receives no gradient because no return target exists; the
  pipeline refuses to invent one.
- Quaternion antipodes give the same orientation loss. Shape, padded-label, nonfinite,
  missing-target, negative-weight, sign-variant, and authority changes fail closed.
  Zero user rows and zero optimizer steps occur. Seventeen checks pass. Evidence:
  `8e110b339aa95ce6708750d08c2ea9438fd515df4758e09ae66668eb7370daa3`.

## Gate 8 — held-out prediction/evaluation boundary — passed

- Validation, calibration, and test each receive a role-distinct request containing
  only the twenty graph inputs and exact record receipts. Requests expose no target
  tensor or target identity, and train or unknown-role requests fail closed.
- Prediction submissions bind request, batch, role, purpose, receipts, rows, shapes,
  finite values, normalized quaternions, positive valid-body uncertainty scales, and
  zero padding. Target-like fields, nonfinite values, malformed quaternions, and
  cross-role substitution are rejected.
- Evaluation opens targets internally and emits only eight scalar scientific metrics
  plus row count. Validation is selection-metrics-only, calibration is
  calibration-only after selection, and test is final-reporting-only; none permits
  fitting or hyperparameter selection.
- Independent rebuilds are identity-equivalent. Request, submission, and metric-report
  tampering fail closed. Fifteen checks pass with zero training rows and optimizer
  steps. Evidence identity:
  `11c67c0881284ce3e9ecca1142366850855a1cb99dcc2813a1c50e0faf086016`.

## Gate 9 — no-code onboarding — passed

- One documented `prepare_body_conditioned_onboarding.py --dry-run` command consumes
  a JSON declaration pointing to mapping JSON, transition JSONL, and loss JSON. It
  compiles, validates, split-audits, materializes, collates, and prepares all three
  held-out requests without source edits.
- The output is self-contained and survives relocation. Direct API and CLI builds
  produce the same onboarding identity and preserve mapping, dataset, target, batch,
  and request lineage.
- `training-launch.json` records the requested device and seed but remains in
  `awaiting_user_confirmation`; launch eligibility and training authority are false.
  Live mode, optional confirmation, undeclared optimizer configuration, authority
  escalation, packaged-input tampering, and launch escalation fail closed.
- Fifteen checks pass with three train rows prepared but zero rows consumed for
  training and zero optimizer steps. Evidence identity:
  `7cbee2cc56c9b1b2c207a49d4ab8181d77df9c4c6fb5447f914691f1e4f02721`.

## Gate 10 — packaging and regression — passed

- A frozen contract binds all nine prior evidence identities and 133 focused checks.
  Independent harness replay reproduces every identity with zero training and no
  physical authority.
- Thirteen required Python modules and five user-facing CLIs match installed bytes.
  Source and installed onboarding inspection produce the same functional digest, and
  the installed no-code CLI reconstructs the same onboarding identity from installed
  examples.
- Packaged dataset tampering fails closed. Strict Python compilation and a native
  warnings-as-errors build pass. The sealed Round 631 predecessor identity remains
  exact.
- The complete registered suite passes 393/393 with zero failure, error, or skip in
  860.42 seconds. Evidence identity:
  `d7693c4fd27872342d4c53189574305e759ba6d6fd6b4753bf6decc9a67e1811`.

## Score update

Round 632 closes the last evidence item in the 2%-weighted product-onboarding
category, moving it from 99% to 100%. Overall evidence-gated completion therefore
increases from 92.70% to **92.72%** (public shorthand **93%**). Actual training stays
2%; no learned quality, calibration, generalization, simulation execution, hardware
execution, or physical safety authority is claimed.
