# Round 171: Physical and Governance Blocker Onboarding

Date: 2026-08-10  
Decision: accepted preflight-only infrastructure, 9/9 gates  
Training calls: 0

## Operator workflow

`physical_onboarding.py scaffold` converts the exact four Round 170 blockers
into four JSON templates, expected schemas, required evidence lists, and explicit
forbidden substitutes. `audit` packages and classifies submissions; `inspect`
recomputes the audit from the denied authority certificate and submitted files.
No source edits or mathematical changes are required.

The analytical fixture submits a deterministic test root, analytical source,
analytical trial attestation, and identifier-only independence argument. All
four are rejected under stable audit ID `956a411e14840507`. A second set of
production-shaped documents passes all four structural preflight checks, but
still requires four external verifications and cannot grant authority.

The portable audit contains 81 verified artifacts and survives deletion,
relocation, and byte reproduction. Missing evidence, path escape, modified
files, overwrite, and a fully rehashed promotion of preflight into authority are
rejected.

## Boundary

Preflight status is permanently:

```text
preflight_only=true
authority_unchanged=true
grant_capable=false
physical_evaluation_authority_granted=false
hardware_approved=false
```

No genuine production governance or physical robot artifacts were supplied.
Further code cannot manufacture them. The next internal build track should
return to the deployable reasoning system: define a stable checkpoint-neutral
inference ABI for sensor state, embodiment, causal rollout, uncertainty,
candidate actions, and abstention that downstream users can connect to their
own trained models without changing core mathematics.
