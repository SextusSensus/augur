# Round 677 External Target Declaration

Copy `target-declaration.template.json`, fill every empty or false evidence-ownership
field, and validate it without changing source code:

```powershell
python declare_round677_external_target.py path\to\target-declaration.json
```

After acceptance, create a fresh campaign workspace and ask the read-only operator for the next required artifact:

```powershell
python scaffold_round677_external_campaign.py path\to\target-declaration.json path\to\new-campaign-directory
python manage_round670_external_hil_campaign.py path\to\new-campaign-directory\campaign.json
```

The scaffold refuses to overwrite an existing directory. It also prepares declaration-bound controller, clock, safety, and attestation templates while leaving measurements and signatures blank. Its submission file is a template, not evidence; copy it to `submission.json` only after every placeholder is replaced and the authentic content-addressed artifacts exist.

## When a laboratory replies

Preserve the original reply bytes beside the structured response, compute their SHA-256, copy `feasibility-response.template.json`, set `source_reply.repository_path` to that relative file path, and record the confirmed capabilities. Then run:

```powershell
python validate_round677_external_feasibility.py path\to\feasibility-response.json
```

This gate records structural feasibility only. It cannot authenticate the correspondent, declare the target, accept evidence, or authorize hardware activity.

Accepted declaration values are identifiers and responsibilities only. Acceptance
does not prove that the robot, sensor, safety system, auditor, or custodian is genuine,
and it does not authorize dispatch. The next gate is the existing signed Round 670
input-only telemetry intake.

Allowed source modes are `real_robot_shadow` and `hardware_in_the_loop`. Allowed first
tasks are `push` and `reach`. The perception system may be RGB-D, motion capture,
fiducial, calibrated depth, or another structured external tracker, but it must expose
covariance, occlusion state, and raw-source commitments.
