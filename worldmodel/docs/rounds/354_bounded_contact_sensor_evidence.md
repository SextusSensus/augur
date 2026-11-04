# Round 354: bounded contact-sensor evidence

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-354-bounded-contact-sensor-evidence.json`.

## Evidence boundary

ABI v24 accepts already-calibrated, typed, timestamped intervals for signed contact
gap and contact-frame relative velocity. Required sensors are fused by closed-interval
intersection. Empty intersections conflict; missing, occluded, invalid, mistimed,
unknown-calibration, wrong-frame, or over-width evidence abstains. Only a complete
accepted contact set publishes deterministic interval midpoints as ABI-v18 inputs.

The entire 4-D gap/velocity box is checked at all 16 corners. Every corner must imply
one ABI-v16 instantaneous mode. Impact stick/slip uses the declared effective masses,
restitution, and friction coefficient—not a tangential-speed shortcut. Support is not
claimed at this pre-resolution boundary; the composed ABI-v23 transaction establishes
history-dependent support after compliant resolution.

## Evidence

The two-sensor fixture fuses gap to `[-0.986, -0.976] m`, tangential velocity components
to `[-0.001, 0.001] m/s`, and normal velocity to approximately
`[-19.625, -19.615] m/s`. All corners are impact-stick. The exact midpoint composes
through ABI v23, which commits with maximum physics residual
$9.203\times10^{-10}$.

Disjoint evidence, threshold-crossing boxes, and all declared evidence limitations
abstain without partial publication. Accepted evidence cannot bypass downstream
solver, support, actuator, thermal, or shared-source rollback. Thirty-two replays are
byte-identical; 128 host timing samples have 7.4 microsecond median, 17.43 microsecond
empirical p95, and 57 microsecond maximum, with no WCET claim. The implementation is
fixed-capacity and allocation-free; all 27 native ABI tests pass.

## Claim boundary

This establishes deterministic conservative adaptation for finite caller-declared
interval records and registry entries. It does not establish raw perception,
calibration truth, device authenticity, sensor independence, probabilistic optimality,
asynchronous fusion, nonlinear interval completeness, WCET, hardware safety,
deployment, or execution authority. The overall project remains incomplete.
