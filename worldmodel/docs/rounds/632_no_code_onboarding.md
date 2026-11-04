# Round 632 No-Code Onboarding

Prepare the complete structured-data substrate from one JSON configuration:

```powershell
python prepare_body_conditioned_onboarding.py `
  --config examples/round632_onboarding/arm.json `
  --output packages/my-body-conditioned-onboarding `
  --dry-run
```

The workflow validates and copies the mapping, JSONL transitions, and loss
configuration; audits causal splits; materializes analytic targets and isolated graph
batches; and prepares target-hidden validation, calibration, and test requests. No
Python or mathematical source edit is required.

The resulting `training-launch.json` is deliberately non-executable. It records the
requested device and seed but remains `awaiting_user_confirmation`, with training
authority false. A later, separately authorized training workflow must obtain explicit
confirmation before it may consume the train role. This dry run consumes no rows for
training, performs no optimizer step, and grants no simulation or hardware authority.
