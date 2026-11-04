# Round 323 preregistration: no-code calibration bundle compiler

Package Rounds 316-322 into a schema-driven workflow that requires data and a
policy manifest, not source-code or mathematical edits.

The manifest must name units, frames, device/version/regime groups, reference
provenance, calibration/evaluation roles, conformal alpha, integer quanta,
minimum group support, jerk extraction windows, drift alternative/delta, label
timeout, and completion floor. The compiler must validate all inputs before
writing anything and emit one immutable bundle containing:

1. grouped orientation-noise calibration and coverage report;
2. sensor-derived episode jerk maxima with rejected-segment reasons;
3. grouped integer jerk calibration and coverage report;
4. bounded-jerk safety parameters keyed by supported group;
5. initialized drift-monitor and delayed-label-ledger policies;
6. source/data/policy hashes, schema versions, claim boundaries, and non-granting
   authority flags.

The sealed harness must test a successful end-to-end build from JSON-only inputs,
deterministic replay, record permutation invariance, unsupported-group abstention,
fail-before-write behavior on malformed units/frames/roles/provenance, tamper
detection, bounded memory/work, and consumption of the emitted bound by the Round
316 safety certificate without manual transformation.

Passing may establish a no-code synthetic calibration/deployment artifact path.
It cannot establish input truth, real-world calibration quality, hardware safety,
deployment authority, or remove the need to collect representative data.

