# Round 514: dependence-cluster remediation manifest

## Result

**PASS — ABI v178, package 1.78.0.**

Round 514 converts failed dependence-cluster policies into deterministic, machine-
readable collection and replacement requirements. It distinguishes diversity deficits
from multiplicity violations instead of treating every failure as a request for more
samples.

## Exact remediation arithmetic

For each stratum and each of seven cluster axes, ABI v178 reconstructs cluster
membership from the original manifest and reports:

- `max(0, minimum distinct - observed distinct)` new clusters required;
- exact memberships above the permitted per-cluster multiplicity;
- canonical existing units to exclude or replace; and
- whether adding new evidence alone can repair the axis.

## Sealed fixture

The composed stratum has four units sharing one parent dataset and one generator
process. Both axes require four distinct clusters and maximum multiplicity one. ABI
v178 therefore reports three new distinct clusters and three excess memberships per
axis. Canonical source units `7`, `11`, and `15` carry combined exclusion-axis mask
`48`, exposing that the same replacements affect both axes. Add-only repair is false.

The all-distinct control emits no collection or exclusion requirement.

## Refusal and abstention evidence

ABI v178 rejects manifest omission or permutation, cluster-identity substitution,
policy relaxation, inconsistent upstream arithmetic, invalid reserved fields, and
output aliasing. Upstream-unavailable evidence and insufficient exclusion-record
capacity remain distinct accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 10/10 gates
- native regression: `181/181` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v178 header SHA-256:
  `06F4409C8ECF22BF40FE1F047617B1A35D72E3FC87E8CC6E6FE70D8E0032ACAA`
- machine-readable record:
  `data/round-514-dependence-cluster-remediation-manifest.json`

## Claim boundary

This round proves exact finite per-axis remediation arithmetic and canonical
exclusions. It does not prove a globally optimal joint plan, independence, causal
learning effects, generalization, safety, controller validity, hardware approval, or
execution readiness. Remediation must be followed by a separate closure audit.

Project completion remains false.
