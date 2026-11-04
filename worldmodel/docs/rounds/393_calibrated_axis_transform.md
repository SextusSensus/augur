# Round 393: calibrated axis-transform validation

## Result

**PASS.** ABI v57 transforms each mapped logical value through bounded affine calibration
and preserves the result as an outward-rounded channel interval.

## Evidence

- positive and negative logical values correctly reverse scale endpoints when required;
- zero-scale calibration reduces to the bounded offset interval;
- each finite affine endpoint is expanded outward by one representable double;
- the entire calibrated interval must lie inside the channel's closed limits;
- any interval escape produces abstention with no candidate;
- calibration-record permutation produces a byte-identical canonical receipt;
- missing, duplicate, unknown-channel, reversed, and nonfinite records fail atomically;
- upstream mapping abstention propagates without reading calibration records;
- only intervals are exposed—no scalar device command, I/O, approval, or authority;
- package 0.57 advertises ABI v57; native/C17 suite passes 60/60.

Implementation: `native/worldmodel_calibrated_axis_transform.cpp`. Verifier:
`experiments/393_calibrated_axis_transform_harness.py`. Machine receipt:
`data/round-393-calibrated-axis-transform.json`.

## Numerical disclosure

ABI v57 evaluates finite binary64 multiplication/addition under the active default
rounding environment, then expands each resulting endpoint by one ULP using `nextafter`.
This is conservative for the implemented single multiply-plus-add expression but is not
an arbitrary-precision proof. Exact physical-limit equality can abstain when the outward
rounding interval crosses that limit.

## Claim boundary

ABI v57 trusts calibration bounds and does not model nonlinear response, hysteresis,
temperature drift, backlash, or calibration aging. It does not communicate with hardware,
approve a robot, generate a command, or authorize execution.

