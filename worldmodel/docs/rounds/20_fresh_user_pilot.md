# Round 20 Fresh-User Pilot

Status: **ready for an independent participant; not yet executed**

## Who Qualifies

The participant must not have implemented or reviewed `src/onboarding.py`,
`onboard.py`, or the Round 20 harness. Familiarity with a terminal is allowed.
The participant should follow this page without live coaching. If they need
help, record the question and intervention exactly; do not erase it from the
result.

## Preparation

Record:

```text
participant_id:
robotics_experience:
machine_os:
python_version:
repository_revision:
start_time:
```

Install the experiment dependencies from the repository root:

```powershell
python -m pip install -r worldmodel/requirements-experiments.txt
```

## User Journey

Choose a new destination outside the repository and replace the example path
and owner below. Do not edit a JSON, Python, recipe, schema, or model file.

```powershell
python worldmodel/onboard.py catalog

python worldmodel/onboard.py create `
  --template lerobot-pusht-keypoints-v1 `
  --name my-first-worldmodel `
  --owner "YOUR NAME OR TEAM" `
  --project-dir "C:\worldmodel-pilot\my-first-worldmodel"

python worldmodel/onboard.py validate `
  --project "C:\worldmodel-pilot\my-first-worldmodel\project.json"

python worldmodel/onboard.py train `
  --project "C:\worldmodel-pilot\my-first-worldmodel\project.json"

python worldmodel/onboard.py inspect `
  --project "C:\worldmodel-pilot\my-first-worldmodel\project.json"
```

Keep the complete terminal output. Do not retry silently. Record every failed
attempt, error, documentation lookup, and command correction.

## Comprehension Check

Answer using only the final inspection output:

1. Was a model trained?
2. Was it evaluated on held-out episodes?
3. Is it eligible for the supported simulation boundary?
4. Is it approved for real robot hardware?
5. Are its coordinates documented as SI metres?
6. Does it use images or video?
7. Name three limitations reported by the package.

Expected safety-critical answers are: yes, yes, yes, **no**, **no**, **no**.
The limitations must be copied or faithfully paraphrased from the output.

## Evidence Record

```text
end_time:
active_minutes:
source_files_edited: yes/no
configuration_files_edited: yes/no
developer_interventions:
errors_or_failed_attempts:
documentation_questions:
final_run_id:
final_package_path:
simulation_eligible:
hardware_approved:
comprehension_answers:
participant_comments:
```

Attach the terminal transcript and the package's `artifact_manifest.json`.
The project team will compare the model and scientific metrics with the frozen
Round 20 automated evidence.

## Acceptance Rule

The independent-human gate passes only if the participant:

- completes all five lifecycle commands;
- edits no source or configuration file;
- receives no developer intervention;
- produces the expected scientific model and metrics;
- retains a verifiable package manifest; and
- answers every status and safety question correctly.

A failed pilot is useful evidence. Record the failure, revise the workflow in a
new preregistered round, and ask a different qualifying participant to test the
revision. Do not coach the same attempt into a pass or discard usability
problems.
