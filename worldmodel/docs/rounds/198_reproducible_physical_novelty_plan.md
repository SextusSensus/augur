# Round 198 - Reproducible Physical Novelty Plan

## Competing hypotheses

When a session disagrees with known support, distinguish:

- `H_novel`: a repeatable, physically coherent new regime;
- `H_known`: another sample from existing support;
- `H_anomaly`: corruption, nonrepeatable novelty, or physically invalid data.

## Evidence required for novelty

Exactly two independently identified acquisition sessions must each contain at
least 40 context records. In the frozen Round 194 geometry:

1. every record has at least four same-session neighbors within twice the source
   support radius;
2. every record has at least four cross-session neighbors within that radius;
3. every record is farther than the frozen connectivity radius from known
   source support;
4. normalized momentum, integration, and energy residuals are each at most one;
5. causal intervention direction is retained;
6. no candidate action or command was executed.

Repeatable candidates already close to known support are classified as known,
not novel. Any failure of repeatability or physics is an anomaly.

## Governance boundary

Novelty classification creates a review candidate only. It does not merge the
new sessions into the reference, retrain, activate, command, simulate, approve
hardware, or expand support. Independent acquisition identities are structural
fixtures here, not externally signed provenance.
