# Round 160: Causal Split-Group and Content Isolation

Date: 2026-08-10  
Decision: accepted, 9/9 gates  
Training calls: 0

## Research question

Can related or copied trajectories cross fit and calibration roles simply by
receiving new program and record names?

Round 160 binds every continuous program to declared causal origin and two
content-derived identities. Role isolation is therefore tested independently of
user-facing names.

## Three leakage identities

For program \(p\), the validator constructs:

1. **Causal group** \(G_p\): producer-declared origin/group identity, constant
   over the program.
2. **Initial signature** \(I_p\): SHA-256 of canonical initial robot position,
   object position, object velocity, and mechanism fingerprint.
3. **Trajectory digest** \(D_p\): SHA-256 of every canonical transition after
   removing record ID, program ID, causal group ID, and role.

For distinct learning roles \(r_i\ne r_j\), readiness requires

\[
G(r_i)\cap G(r_j)=\varnothing,
\qquad
I(r_i)\cap I(r_j)=\varnothing,
\qquad
D(r_i)\cap D(r_j)=\varnothing.
\]

The first condition captures declared relatedness. The second detects renamed
programs with the same physical start. The third detects copied physical
programs after all split and identity labels are changed.

Programs may share a causal group inside one role. This permits related
interventions to remain grouped together instead of forcing a false one-program
per-origin assumption.

## Versioned contracts

- record schema:
  `worldmodel-canonical-grouped-physical-transition/1.0`;
- dataset manifest:
  `worldmodel-recursive-dataset-manifest/1.4`;
- group isolation: `exclusive-role`;
- initial signature: `sha256-canonical-pre-state-mechanism`;
- trajectory digest: `sha256-identity-free-canonical-program`.

Role, mechanism, and causal group are invariant within each continuous program.
An empty group or weakened split contract is refused.

## Evidence

The clean fixture has 42 programs and 42 causal groups: 14 in observational
fit, 14 in on-policy fit, and 14 in calibration.

- cross-role causal-group collisions: `0`;
- cross-role initial-state collisions: `0`;
- cross-role trajectory-digest collisions: `0`;
- source and ingested semantic audits: `2`;
- source deletion, relocation, and byte-identical reproduction: passed;
- declared cross-role group mutation: rejected;
- renamed identical initial state: rejected;
- copied physical trajectory with new identities: rejected;
- mid-program or empty causal group: rejected;
- weakened split contract: rejected;
- two fit programs sharing one fit-only group: accepted.

Readiness identity: `ff8ac69ba08c2e72`.

## Boundary and next proof

Accepted claim: declared causal groups, exact initial states, and exact
identity-free trajectory content cannot cross the current learning roles.

Not accepted: approximate near-duplicate detection, externally attested origin
provenance, a nonempty sealed future-test role, independently collected robot
data, training, evaluation, simulation eligibility, or hardware approval.

Exact hashes cannot identify trajectories that differ only by sensor rounding
or tiny perturbations. Round 161 should add dimensioned measurement resolution
to the data contract and derive role-to-role distances for initial state and
normalized trajectory content. A near-duplicate threshold must follow declared
sensor resolution rather than post-hoc performance tuning.
