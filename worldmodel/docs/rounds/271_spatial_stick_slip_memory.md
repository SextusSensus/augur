# Round 271 - Spatial stick-slip memory

Date: 2026-08-11

## Result

PASS, 10/10 preregistered gates.

This round adds stable-identity temporal state after the accepted instantaneous
product-cone friction solve. It records separation, zero-friction, stick, and slip
regimes; age and transition events; transported tangent displacement; and
cumulative slip distance. It returns no new impulse or command.

Tangent memory is parallel-transported by the minimum rotation between successive
contact normals. Antipodal normals abstain because the transport axis is ambiguous
without a material contact frame. Stick uses distinct entry and exit speed
thresholds, preventing observation noise from causing regime chatter.

## Sealed evidence

- Gates: `10/10`.
- Rotating-normal transport steps: `100`.
- Maximum transported tangency error: `1.06e-22`.
- Maximum transported norm error: `1.69e-21`.
- Noisy hysteresis observations: `102`; stick-to-slip transitions: `1`.
- Slip reversal displacement: `0`; cumulative distance: `0.2`.
- Contact permutation error: `0`.
- Real Round 270 outputs composed: `300`.
- Real regimes: `674` separate, `49` stick, `599` slip.
- Constructed zero-friction regime: accepted with zero tangent memory.

## Claim boundary

Demonstrated: validated 3D tangent-plane memory, minimum-rotation transport,
hysteretic stick/slip classification, release/re-entry reset, stable contact-ID
permutation, and composition with certified spatial friction evidence.

Not demonstrated: feedback of memory into force or impulse, tangential compliance,
persistent normal loading, autonomous contact identity association, hardware
safety, or execution authority.

Artifacts:

- `src/spatial_stick_slip_memory.py`
- `experiments/271_spatial_stick_slip_memory_harness.py`
- `data/round-271-spatial-stick-slip-memory.json`
- `docs/rounds/271_spatial_stick_slip_memory_plan.md`

