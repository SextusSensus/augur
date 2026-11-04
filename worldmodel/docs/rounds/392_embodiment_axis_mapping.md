# Round 392: embodiment axis-mapping validation

## Result

**PASS.** ABI v56 validates a dimension-preserving bijection from an ABI v55 logical
intent to unique embodiment-interface channels, with exact mode/unit agreement and
closed per-axis numeric limits.

## Evidence

- logical axes `[0, 1]` canonically map to channels `[100, 101]`;
- values exactly at both declared limit boundaries pass;
- a value outside either boundary yields explicit abstention with no candidate;
- manifest storage permutation produces a byte-identical canonical receipt;
- missing/duplicate axes, duplicate channels, incompatible modes/units, invalid limits,
  nonfinite limits, identity mismatch, and unknown revision fail atomically;
- upstream intent abstention propagates without selecting an axis mapping;
- no device I/O, driver call, bus address, hardware approval, or execution authority;
- package 0.56 advertises ABI v56; native/C17 suite passes 59/59.

Implementation: `native/worldmodel_embodiment_axis_mapping.cpp`. Verifier:
`experiments/392_embodiment_axis_mapping_harness.py`. Machine receipt:
`data/round-392-embodiment-axis-mapping.json`.

## Meaning

The same hardware-neutral reasoning result can now be checked against a robot or virtual
embodiment manifest without changing the reasoning model. Structural incompatibility is
an invalid manifest; a structurally valid but out-of-limit proposal is an abstention.

## Claim boundary

ABI v56 trusts the supplied manifest identities, units, channels, and limits. It does not
prove calibration, device presence, actuator health, limit provenance, dynamic safety,
hardware approval, command timing, or execution authorization.

