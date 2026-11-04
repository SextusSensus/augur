# Round 442 preregistration: robust embodiment axis mapping

## Objective

Map an ABI v105 semantic action proposal into a caller-declared embodiment axis schema
using a bijective source-to-device axis mapping. Preserve action units and bounds while
applying declared sign conventions. Upstream abstention must remain empty.

The mapping receipt must bind the exact ABI v105 content identity, source and target
embodiment/action-space identities, mapping schema, and calibration provenance. It must
not address a device driver or transmit a command.

## Preregistered gates

1. reproduce identity, permutation, and sign-reversal mappings for every action mode;
2. preserve values and bounds under sign reversal, including correct lower/upper swap;
3. require a bijection with unique source/target axes, complete channel coverage,
   unit preservation, finite scale signs restricted to \(\{-1,+1\}\), and zero tails;
4. abstain structurally on upstream abstention;
5. reject stale identities, mixed embodiment/action spaces, incomplete/duplicate maps,
   invalid signs, hidden data, nonfinite inputs, and aliases atomically;
6. expose deterministic C17 ABI v106 with no controller, runtime, hardware, safety,
   policy, or execution authority.

## Claim boundary

Passing will establish symbolic axis correspondence and sign convention handling. It
will not prove encoder calibration, actuator feasibility, dynamics compatibility,
controller stability, safety, or permission to communicate with hardware.
