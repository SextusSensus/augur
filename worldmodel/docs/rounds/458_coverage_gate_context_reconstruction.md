# Round 458 result: coverage-gate physical-context reconstruction

## Result

PASS. ABI v122 reconstructs the physical context behind an ABI v121 statistical
decision by verifying the complete content-identity chain

\[
\text{ABI v121 gate}\rightarrow\text{ABI v120 bound}\rightarrow
\text{ABI v119 audit join}.
\]

It exposes the originating dataset, split, audit partition, source, sensor, embodiment,
action space, and ordered axes/units while preserving sufficient, insufficient, and
abstained status without promotion.

## Verified gates

- content identities for all three receipts and both embedded parent links;
- reconstruction of dataset/split/partition/source/sensor/body/action-space context;
- ordered physical axes and units identical to the audited context;
- threshold, failure probability, assumption declaration, limiting axis, lower bound,
  and signed-margin preservation;
- crossed chains, stale identities, forged parent math/status, malformed receipts,
  context changes, hidden tails, reserved data, and aliases reject atomically;
- insufficient and abstained chains cannot become sufficient during reconstruction;
- deterministic C17 ABI v122, package 1.22.0 metadata, and 125/125 native tests.

## Claim boundary

ABI v122 establishes ownership of a statistical evidence decision by one declared
physical context. It does not yet establish compatibility with an action proposal or
live state, prove IID sampling, certify hardware or safety, authorize a controller or
policy, activate a runtime, or permit execution.

Evidence: `data/round-458-coverage-gate-context-reconstruction.json`.

