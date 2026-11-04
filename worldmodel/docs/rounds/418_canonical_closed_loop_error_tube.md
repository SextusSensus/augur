# Round 418: canonical closed-loop error-tube layer

## Result

**PASS.** Logical ABI v62 was first corrected to retain its complete controller
recurrence evidence. Canonical ABI v82 now serializes and independently verifies the
finite-horizon position, rate, and generalized-force error tube over canonical ABI v81.

## Representation and mathematics

The variable `WMET` schema-1 record has a 152-byte base plus 104 bytes per active axis
and 16 bytes per active matrix element. Its exact size is

`152 + 104d + 16d²` bytes.

It retains the channel-ordered interval controller matrix, all initial and additive
disturbance radii, horizon and timestep, induced infinity-norm contraction bound, all
three outward-rounded recurrence maxima, child-derived physical margins, controller
provenance and identities, and typed child

`(kind=12 transient_energy_budget, logical_abi=61, canonical_abi=81, child_digest)`.

The resolver binds the exact ABI v81 child; recomputes the interval row norm; propagates
all three coupled recurrences through every declared step; recomputes position, rate, and
force margins from the child; and reproduces valid or abstained state exactly.

## Evidence

- nominal, axis-permuted, noncontractive, margin-escape, and child-abstention receipts
  resolve byte-for-byte;
- matrix/radius/maxima/margin/contraction tampering is rejected;
- malformed framing, wrong child digest, and insufficient capacity fail atomically;
- the two-axis record is 424 bytes and abstention is 152 bytes;
- the complete parent-plus-child canonical graph through ABI v70 is 3,180 bytes;
- package 0.82 exposes a strict C17 ABI v82 surface; the complete suite passes 85/85.

Verifier: `experiments/418_canonical_closed_loop_error_tube_harness.py`. Machine receipt:
`data/round-418-canonical-closed-loop-error-tube.json`. Witness correction verifier:
`experiments/418_abi62_witness_correction_harness.py`.

## Claim boundary

Portable composition reaches logical ABI v62. This certifies a supplied discrete,
finite-horizon interval recurrence. It does not identify the controller, prove
continuous-time or global stability, guarantee scheduling, open device I/O, approve
hardware, deliver commands, or authorize execution.

