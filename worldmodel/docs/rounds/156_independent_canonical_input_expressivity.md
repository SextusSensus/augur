# Round 156: Independent Canonical-Input Expressivity

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Research question

Can the readiness lifecycle accept a newly authored physical dataset, recipe,
envelope policy, and embodiment without changing source code, or is it secretly
bound to the Round 150-154 reference identities and counts?

Round 156 answers this for one canonical planar action slice. It does not claim
arbitrary robot or action-space support.

## Independent fixture

The fixture contains 378 structured records divided into three disjoint roles:

| Role | Records |
|---|---:|
| observational fit | 126 |
| on-policy fit | 126 |
| calibration | 126 |

Every role crosses two analytical mechanism settings, seven actions, and branch
depth labels one through nine. Both contact and noncontact outcomes occur. The
three JSONL role artifacts are checksum-bound by the dataset manifest.

The fixture uses no earlier record, manifest, recipe, policy, or embodiment
hash. Its embodiment is a three-degree-of-freedom carriage that exposes a
two-dimensional Cartesian-velocity canonical slice. This demonstrates adapter
projection into the current core contract; it does not demonstrate native
three-axis dynamics reasoning.

## Analytical construction

For action vector \(a\), damping parameter \(\lambda\), and contact indicator
\(c\), the deterministic fixture uses

\[
v^+ = g(c,\lambda)a,
\qquad
g(c,\lambda)=
\begin{cases}
0.52-0.5\lambda, & c=1,\\
0.04, & c=0,
\end{cases}
\]

and the nonnegative normal-impulse label

\[
J_n = 0.18\,c\,(1-\lambda)\lVert a\rVert_2.
\]

These equations create dimensioned, finite, deterministic contract fixtures.
They are not presented as a high-fidelity robot simulator or learned model.
Branch-depth labels exercise manifest expressivity but do not establish
continuous recursive trajectories.

## Generalized invariants

The readiness validator no longer requires one historical run ID or exactly
6,810 extreme outcomes. It now requires the underlying scientific invariants:

- a validated, resolved, untrained recursive-physical-transition recipe;
- positive and matching observational-fit, on-policy-fit, and calibration roles;
- a nonempty future-reserved mechanism boundary and zero opened-transfer use;
- complete policy accounting over every record;
- zero invalid command/workspace records at readiness time;
- no clipping, relabeling, or physical-value mutation;
- cryptographic policy lineage to the dataset manifest;
- equality between policy and embodiment command, input-speed, and workspace
  bounds;
- agreement between extreme-outcome counts and observed maxima; and
- canonical state/action semantics, adapter separation, and independent safety
  ownership.

Under these rules, zero extreme outcomes are valid when the observed post-state
maximum remains inside the declared input envelope. The Round 154 reference,
which has 6,810 extreme outcomes, remains valid with readiness identity
`7469c401e22dd29e`.

## Evidence

Round 156 passes:

1. two fresh, byte-identical fixture materializations;
2. independence from all four reference artifact hashes and identities;
3. record-level role, checksum, field, finiteness, contact, and depth audit;
4. full create/validate/resolve/inspect lifecycle for the new inputs;
5. two byte-identical operator readiness packages;
6. eight semantic mutation refusals across recipe, data, policy, and embodiment;
7. unchanged non-training/nondeployment authority; and
8. unchanged Round 154 reference identity.

The new fixture resolves to readiness identity `a45bde853e4afbb1` with 252 fit
records, 126 calibration records, 378 deployment-supported records, and zero
extreme-outcome records.

## Boundary and next proof

Accepted claim: one new record-backed canonical planar dataset, recipe, policy,
and embodiment can resolve without source edits or training.

Not accepted: independently collected robot evidence, arbitrary state/action
spaces, native three-axis reasoning, recursive trajectory validity, trained
weights, predictive performance, simulation eligibility, or hardware approval.

At Round 156 acceptance, the public `create` command ingested the dataset
manifest but not its record artifacts. Round 157 subsequently closes that gap
with transitive dependency ingestion. The next remaining question is whether
portable record semantics are re-derived generically rather than trusted from
manifest declarations.
