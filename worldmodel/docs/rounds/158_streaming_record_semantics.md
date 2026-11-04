# Round 158: Streaming Canonical Record Semantics

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Research question

Can a checksum-valid portable manifest misstate the physical records it names?
Round 158 removes that trust boundary for one explicit canonical transition
schema by independently streaming and re-deriving dataset coverage and envelope
policy quantities.

## Explicit transition contract

`worldmodel-canonical-physical-transition/1.0` distinguishes:

\[
(s_t, a_t, \Delta t, s_{t+1}, c_t, J_t, m),
\]

where \(s_t\) and \(s_{t+1}\) contain robot position, object position, and
object velocity; \(a_t\) is the Cartesian velocity command; \(c_t\) is contact
occurrence; \(J_t\) is nonnegative normal impulse; and \(m\) is the mechanism
fingerprint. Record and program identities, role, and branch depth are explicit.

This repairs the ambiguity in the earlier fixture, which did not distinguish an
input velocity from a realized outcome velocity strongly enough to reclassify
deployment envelopes from records.

## Bounded-memory derivation

The validator processes JSONL one record at a time. It retains only identifier
sets, categorical counters, and maxima. For every record it verifies:

- exact fields and valid JSON without nonfinite constants;
- unique record identity and nonempty program identity;
- agreement between record role and artifact role;
- two-dimensional finite positions, velocities, and action;
- positive branch depth and exact control duration;
- Boolean contact, finite nonnegative impulse, and zero impulse for noncontact;
- finite, nonempty mechanism metadata; and
- envelope classification from action, pre-state, post-state, and all positions.

It independently derives:

- all four role counts;
- unique programs, actions, mechanisms, and branch depths;
- contact and noncontact counts;
- maximum absolute position and pre/post object speed;
- deployment, extreme-outcome, recovery-input, invalid-command, and
  invalid-workspace counts; and
- role-specific command, pre-state, post-state, and position maxima.

Every derived value must agree with both the dataset manifest and envelope
policy. Version 1.2 sources are streamed once before project creation and again
from ingested copies during readiness validation.

## Evidence

The accepted fixture contains 378 records across 42 disjoint programs, three
roles, seven actions, two mechanisms, and depths one through nine. Both contact
regimes occur.

- bytes streamed per validation: `223,723`;
- maximum parser line: `614` bytes (`0.2744%` of the corpus);
- source records preverified: `378`;
- ingested records reverified: `378`;
- dataset declaration mutations rejected: `8`;
- policy declaration mutations rejected: `4`;
- malformed or inconsistent record mutations rejected: `9`;
- record-derived envelope mutations rejected: `4`;
- rejected projects written: `0`;
- readiness identity: `82c3e8b02f8296af`.

## Boundary and next proof

Accepted claim: explicit portable transitions are streamed with bounded memory,
and their declared coverage and envelope policy are independently re-derived
before and after ingestion without training.

Not accepted: temporal continuity between adjacent depths, independently
collected robot evidence, a large-corpus throughput result, trained weights,
predictive accuracy, simulation eligibility, or hardware approval.

Round 159 should introduce continuous program trajectories and require exact
depth ordering, one initial state, adjacency
\(s_{t+1}^{(d)}=s_t^{(d+1)}\), constant mechanism/role within a program,
terminal-depth completeness, and no duplicate or missing transitions. This is
necessary before these portable records can support recursive world-model
training honestly.
