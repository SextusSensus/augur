# Round 413 preregistration: canonical calibrated-axis transform layer

## Objective

Canonicalize ABI v57 interval-affine calibration as a typed parent of canonical ABI v76,
preserving outward-rounded physical uncertainty and containment decisions.

## Contract

Encode status, dimension, calibration revision/set/provenance, embodiment/schema,
candidate/action space, and dimension-ordered tuples
`(channel, calibrated_lower_bits, calibrated_upper_bits, channel_lower_bits,
channel_upper_bits)`, plus child tuple

`(kind=embodiment_axis_mapping, logical_abi=56, canonical_abi=76, id=H(E_56(mapping)))`.

For a valid child, every channel has one finite interval scale and offset calibration.
The resolver binds the already-computed outward-rounded calibrated interval and recomputes
containment within the channel limits. Calibration input order must not affect identity.
Upstream abstention yields the unique zero-dimensional receipt.

## Gates

1. replay signed, zero-scale, permuted, escaping, boundary and upstream-abstention receipts;
2. recompute and bind the canonical ABI v76 child digest;
3. bind channels, dimension, embodiment, schema, candidate and action space;
4. require finite ordered calibrated intervals and channel limits;
5. recompute containment and canonical valid/abstained status;
6. preserve exact outward-rounded binary64 endpoints and exclude inactive capacity;
7. prove calibration-order-independent identity and round-trip idempotence;
8. reject wrong child, malformed, duplicate, NaN/infinite and capacity failures atomically;
9. report variable parent and complete descendant graph sizes;
10. deterministic C17/package API with scalar command and execution authority false.

## Claim boundary

Passing will establish canonical ABI v57 over ABI v76 through v70. It records verified
calibration evidence; it does not estimate calibration, produce a scalar device command,
open I/O, approve hardware, deliver commands, or authorize execution.
