# Round 326: corrected JavaScript public configuration view

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-326-corrected-javascript-public-view.json`; the corrected conformance
manifest is `data/round-326-abi-conformance-manifest.json`.

## Correction and evidence

Numeric lexemes now carry a private JavaScript `Symbol` in the internal AST.
Section, bundle, and configuration hashes are computed on that tree. A separate
recursive public-view conversion emits finite ordinary numbers; public re-encoding
is explicitly not accepted as canonical evidence.

- Internal/Python configuration ID:
  `0bba13e7...159581b`.
- Public wrapper objects: false.
- Exact public bounds: `11,145,000 rad/s^3` and `0.00054 rad`.
- Exact monitoring alpha: `0.1`.
- Supported, unsupported, and missing-state outcomes conform.
- All Round 325 tamper and JSON edge vectors still reject.
- Fresh-process replay passes; JavaScript process time is `0.0761 s`.
- Round 325 evidence and golden-manifest SHA-256 values remain immutable.
- Both outputs remain proposal-only and non-granting.

## Claim boundary

This establishes Python/JavaScript conformance for the declared ABI and vectors.
It does not establish C++, Rust, ROS, hard real-time, hardware safety, deployment
approval, or authority.

