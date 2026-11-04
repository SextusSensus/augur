# Round 155: Operator-Isolated Self-Service Readiness

Date: 2026-08-10  
Decision: accepted, 8/8 automated gates  
Training calls: 0

## Outcome

Round 155 removes two operator-facing barriers from the integrated readiness
lifecycle. A downstream operator can now create a self-contained project without
writing JSON or calculating hashes, and can resolve the package entirely inside
an operator-owned directory outside this repository. The operator does not edit
the implementation and cannot invoke training through this interface.

This is an automated operator-isolation result. It is not yet evidence from an
independent human or from a genuinely new company dataset and embodiment.

## Public lifecycle

The guided command surface is exactly:

```text
create -> validate -> resolve -> inspect
```

`create` copies the four supplied artifacts into `inputs/`, calculates their
SHA-256 identities, writes relative paths, and produces `project.json`.
`validate` checks cryptographic lineage and physical semantics. `resolve` emits
a non-overwriting readiness package. `inspect` verifies the package before
reporting it. There is no `train` command.

## Operator command

From any working directory, an operator can run:

```powershell
python D:\path\to\worldmodel\readiness.py create `
  --project-dir D:\operator-work\physical-reasoner `
  --name physical-reasoner `
  --owner "ROBOTICS COMPANY" `
  --purpose "Prepare bounded recursive physical reasoning" `
  --resolved-recipe-plan D:\inputs\resolved_training_plan.json `
  --record-derived-dataset-manifest D:\inputs\dataset_manifest.json `
  --envelope-policy-manifest D:\inputs\envelope_policy.json `
  --embodiment-manifest D:\inputs\embodiment_manifest.json

python D:\path\to\worldmodel\readiness.py validate `
  --project D:\operator-work\physical-reasoner\project.json
python D:\path\to\worldmodel\readiness.py resolve `
  --project D:\operator-work\physical-reasoner\project.json
python D:\path\to\worldmodel\readiness.py inspect `
  --package D:\operator-work\physical-reasoner\packages\readiness-v0_1
```

Validation failures return a structured JSON error on standard error with exit
code `2`. They do not expose an implementation traceback. Existing project or
package paths are refused instead of overwritten.

## Gauntlet evidence

The harness proves:

1. only `create`, `validate`, `resolve`, and `inspect` are exposed;
2. all four inputs are copied and hashed automatically;
3. a project created outside the repository remains valid after relocation;
4. two fresh operator projects produce the same identity and byte-identical
   packages;
5. hidden adapter planning is rejected with a structured diagnostic;
6. project and package overwrite attempts are rejected;
7. exports cannot escape the operator-owned project directory; and
8. operator execution changes no source, launches no training, and grants no
   evaluation, simulation, or hardware authority.

The reproduced readiness identity is `a4eabca635832155`. It differs from the
Round 154 reference identity because project identity metadata is deliberately
part of the readiness identity.

## Claim boundary and next proof

Accepted claim: operator-isolated self-service mechanics work with relocated
compatible fixtures, without manual checksums, source changes, or training.

Not accepted: independent-human usability, arbitrary external-data support, a
new embodiment mapping, trained weights, scientific model evaluation,
simulation eligibility, or hardware approval.

The next proof must replace at least the dataset and embodiment fixtures with a
small independently authored canonical input. It should measure whether the
current schemas express the new embodiment without source edits and record each
operator correction needed to reach either a valid package or a precise,
scientifically justified refusal.
