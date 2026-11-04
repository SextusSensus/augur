# Round 318 preregistration: exact jerk-calibration representation

Preserve Round 317 at 9/10. Replace decimal `linspace` fixture construction with
integer angular-jerk quanta. Calibration order statistics operate on nonnegative
integers in a declared unit scale; conversion to `rad/s^3` occurs only at the
dispatch boundary. The target rank-45 arm value must equal integer `9,500,000`
exactly and dispatch as floating `9500000.0` exactly.

Replay every Round 317 gate without weakening its thresholds. Additionally test:

1. integer schema validation rejects booleans, fractions, negatives, and overflow;
2. serialized calibration preserves integer values and a declared unit scale;
3. rank and bound remain exact under record permutation and canonical round trip;
4. coverage decisions agree exactly before and after serialization;
5. Round 317's floating-fixture negative evidence hash remains immutable.

Passing may establish exact reproducible grouped split-conformal jerk calibration
for the declared integer-unit datasets. It cannot establish deployment
exchangeability, universal conditional coverage, sensor-derived jerk quality,
real-hardware safety, or authority.

