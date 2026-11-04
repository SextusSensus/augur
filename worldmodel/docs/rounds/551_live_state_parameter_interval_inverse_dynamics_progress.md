# Round 551 live state-and-parameter interval inverse dynamics: sealed progress

Status: sealed  
ABI: v214  
Date: 2026-08-16

## Result

ABI v214 combines ABI v213 position, velocity, and acceleration boxes with ABI v211
spatial-inertia, gravity, base-acceleration, and external-wrench boxes in one
outward-rounded fixed-base recursive Newton-Euler evaluation. It publishes generalized
torque/force and six-component transmitted-wrench enclosures for every body.

The evaluator content-binds and revalidates all five supplied certificates. It
independently replays ABI v211 byte-for-byte, requires ABI v209 nominal effort and
every nominal transmitted wrench to lie inside the combined result, and rejects
noncanonical or inconsistent state boxes atomically.

## Mathematical verification

- Every elementary binary64 add, subtract, multiply, divide, square, matrix product,
  cross product, and reverse wrench accumulation is widened with `nextafter`.
- Sine and cosine on `[-4,4]` use degree-29/30 Taylor interval sums with explicit
  degree-31/32 Lagrange bounds; inputs outside that audited domain conservatively
  return `[-1,1]` and publish saturation witnesses.
- A public ABI v214 diagnostic exposes the exact sine/cosine bounds used by the
  dynamics kernel. Ten thousand randomized intervals, each checked at 257 phases,
  plus critical, zero-width, sign, boundary, and saturated cases pass.
- A separate 200,001-phase long-double audit checks both Taylor remainder bounds.
- One thousand prismatic samples vary physical mass, gravity, external load, and
  state; one thousand revolute samples cover configuration, velocity, and
  acceleration.
- Two thousand additional multibody samples cover serial revolute, branched
  prismatic, and mixed revolute-prismatic trees. Every joint effort and all six
  transmitted-wrench components contain the independent nominal ABI v9 result.
- Permuted state records reproduce canonical per-joint results, exact aggregate ties
  choose the smallest joint identity, and duplicate identities are rejected.
- Missing, stale, substituted, non-containing, nonfinite, overflowing, wrong-version,
  wrong-unit, trailing, malformed-parameter, aliased, and deterministic cases are
  covered; rejected evaluations preserve both outputs byte-for-byte.

## Platform and packaging evidence

- Windows MSVC: 246/246 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3: 247/247 tests pass warning-clean.
- Independent installed-SDK consumers report ABI v214 on Windows and Linux.
- Installed metadata reports ABI v214 on both platforms.
- All 213 installed public headers match source on both platforms.
- Public header SHA-256:
  `8E477C5C50EB1DE89F333FDB6C96631CBB1B2F75894B0E7206C3FDAD3C485BC9`.

## Preserved boundary

The certificate is an inclusion enclosure for the declared finite binary64 state and
parameter boxes. It is not a tight interval hull and does not prove that those boxes
contain the real robot or environment, that every coefficient combination is a
physically realizable rigid body, or that calibration and statistical coverage are
valid. Actuator feasibility, feedback stability, collision freedom, hardware or
safety approval, deployment, runtime activity, and execution authority remain false.
