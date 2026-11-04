# External real/HIL shadow-trace submission

Copy this directory outside the repository, replace every `REPLACE_...` value, and
provide the five content-addressed artifacts named in `submission.json`. No source
code or model changes are required.

`input-batches.jsonl` must contain at least 256 lines. Each line is one four-frame
`worldmodel.hardware-telemetry-batch.v1` object satisfying the Round 670 telemetry
contract. Use `source_mode: hardware_in_the_loop` or `live_robot`. Video and image
files are excluded; this interface consumes structured physical state only.

The controller, clock, safety, and external-attestation JSON files must document the
named controller semantics, timestamp/sequence source, existing robot safety boundary,
and responsible external authority. Their exact bytes and SHA-256 values go in the
manifest.

Outcomes remain with the named custodian. Submit only their SHA-256 commitment. Do
not provide outcomes until input qualification, deterministic role commitment, model
choices, and the later outcome-opening authorization are sealed.

Local validation checks structure and content integrity. It cannot prove that a trace
came from real hardware. An independent external evidence auditor must approve source
authenticity before protected roles can be assigned. Nothing in this submission grants
actuator, deployment, or physical-execution authority.

## No-code campaign status

After copying this directory, replace `REPLACE_WITH_CAMPAIGN_ID` and every artifact
path in `campaign.json` as needed. Run this command repeatedly from the repository:

```text
python manage_round670_external_hil_campaign.py path/to/campaign.json
```

The command is read-only. It validates the completed receipt chain, stops at the first
missing or invalid stage, and prints the exact next tool invocation. Its ten stages
cover intake, external qualification, protected roles, resettable HIL qualification,
candidate-execution authorization, frozen choices, custodian release, protected
evaluation, and independent replay/sealing.

The operator is a workflow aid, not an evidence authority. Only the underlying
cryptographic validators and byte-exact replay seal can establish an external result.

When the operator reaches `frozen_shadow_choices`, run the returned command:

```text
python freeze_round670_protected_shadow_choices.py input-batches.jsonl --roles results/protected-role-commitment.json --generated-at-utc 2026-08-22T12:00:00Z --choices results/frozen-choices.jsonl --manifest results/frozen-choice-manifest.json
```

This reruns the sealed ensemble and independent supervisor for all 256 protected input
receipts. It refuses to run if roles differ, outcomes are already open, inputs are
duplicated, or the prerequisite evidence changes.

After the protected evaluation and external seal exist, independently recompute the
entire raw campaign with:

```text
python replay_round670_full_external_hil_campaign.py path/to/campaign.json --auditor-registry path/to/auditor-registry.json --custodian-registry path/to/custodian-registry.json
```

This does not merely inspect receipts. It reconstructs intake, signature qualification,
roles, HIL reset qualification, execution authority, all frozen model choices, custody
release, protected metrics, and the final seal from the original artifacts.
