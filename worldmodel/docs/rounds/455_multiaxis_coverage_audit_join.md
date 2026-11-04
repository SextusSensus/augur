# Round 455 result: complete multiaxis coverage-audit join

## Result

PASS. ABI v119 joins exactly one content-bound ABI v118 audit to every ABI v117
bound/axis, accepts the audit receipts in any input order, and restores canonical axis
order. It preserves every axis's successes, trials, and reduced empirical fraction
without pooling them.

The weakest observed axis is selected by exact rational comparison,

\[
\frac{c_i}{m_i}<\frac{c_k}{m_k}
\iff c_i m_k<c_k m_i,
\]

with checked products and deterministic axis-ID tie-breaking.

## Verified gates

- complete, order-independent receipt joining with ordered axis preservation;
- exact weakest-axis selection and deterministic equal-fraction tie-breaking;
- independent recomputation of every ABI v118 coverage count and reduced fraction;
- common audit dataset, split, partition, source, sensor, embodiment, and action space;
- exact correspondence between ABI v117 bounds and ABI v118 audits;
- upstream or per-axis abstention propagation without a fabricated weakest axis;
- omissions, extras, duplicate receipts, stale hashes, context/axis/unit/bound mismatch,
  forged arithmetic, malformed receipts, hidden tails, reserved fields, and aliases
  reject atomically;
- deterministic C17 ABI v119, package 1.19.0 metadata, and 122/122 native tests.

## Statistical boundary

ABI v119 proves receipt completeness and identifies the minimum empirical per-axis
coverage on the supplied audit sample. It does not pool trials, create a confidence
interval, prove exchangeability or independence, establish joint trajectory coverage,
authenticate sensors, certify hardware, or authorize control or execution.

Evidence: `data/round-455-multiaxis-coverage-audit-join.json`.

