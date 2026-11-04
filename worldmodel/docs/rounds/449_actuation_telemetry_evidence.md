# Round 449 result: actuation telemetry evidence boundary

## Result

PASS. ABI v113 defines one platform-neutral evidence record for hardware, simulation,
and virtual experiences while preserving the source type. It represents four ordered
events independently:

1. command reported transmitted;
2. command reported accepted by the device;
3. actuation reported attempted;
4. post-command state reported measured.

A complete ordered chain produces a complete evidence receipt. Any valid prefix,
including no reported stages, produces an abstention. Contradictory stage presence or
ordering rejects atomically.

## Verified gates

- hardware, simulation, and virtual-experience source identities remain distinct;
- exact ABI v112 provenance and previous/prior-proposal content identities;
- exact candidate, device, session, sequence, embodiment, action-space, clock, axis,
  unit, and commanded-value lineage;
- finite measured channels and canonical zero tails;
- valid missing/partial evidence abstains rather than being misreported as failure;
- stale hashes, invalid sources, mixed candidates/bodies/clocks, invalid stage order,
  reordered or hidden channels, altered values, nonfinite measurements, malformed
  parents, reserved data, and aliases reject atomically;
- deterministic C17 ABI v113, package 1.13.0 metadata, and 116/116 native tests.

## Truth boundary

ABI v113 proves only structural consistency and internal lineage of supplied telemetry.
It does not authenticate the producer, calibrate the measurement, prove that a device
really moved, approve hardware, or authorize execution. Those authority fields remain
false even for a structurally complete hardware report.

Evidence: `data/round-449-actuation-telemetry-evidence.json`.

