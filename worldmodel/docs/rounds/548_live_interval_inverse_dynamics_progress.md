# Round 548 live interval inverse dynamics: sealed progress

Status: sealed  
ABI: v211  
Date: 2026-08-16

## Result

ABI v211 propagates closed intervals over spatial-inertia coefficients, gravity, base
spatial acceleration, and external body wrenches through the exact ABI v208 kinematic
state. Every interval arithmetic operation is rounded outward with binary64
`nextafter`. The certificate publishes generalized torque/force and transmitted-body-
wrench enclosures while preserving stable width and maximum-absolute witnesses.

The evaluator recomputes ABI v209 independently and requires a byte-identical nominal
certificate attached to the exact ABI v208 content identity. Each uncertainty record
must uniquely match a body, contain the nominal coefficient/wrench values, and preserve
the model, embodiment, and action-space lineage.

## Mathematical verification

- 1,000 prismatic samples vary mass-like spatial coefficients, gravity, and external
  force and remain inside the published force interval.
- 1,000 physically realizable revolute samples vary mass, centre of mass, and inertia;
  their signed off-diagonal spatial-inertia coefficients and resulting torques remain
  inside the preregistered coefficient enclosure.
- Zero-width, serial, branched, fixed-joint, arbitrary uncertainty-record order, exact
  ties, and recursive child-wrench transport pass.
- Missing, duplicate, non-containing, trailing, stale-lineage, overflowing, aliased,
  and malformed inputs fail; malformed failures leave caller outputs unchanged.

## Platform and packaging evidence

- Windows: 239/239 tests pass.
- Linux Ubuntu 24.04/GCC: 240/240 tests pass warning-clean.
- Independent installed-SDK consumers report ABI v211 on Windows and Linux.
- Installed metadata reports ABI v211 on both platforms.
- All 210 installed public headers match source on both platforms.
- Public header SHA-256:
  `C0A88CD7DB037DF7B58D9F45ADF6DF3D844D7B98112971148BFDC7A6243D7D77`.

## Preserved boundary

The result is a directed-rounding inclusion enclosure, not generally the tight interval
hull. It does not prove every independent spatial coefficient combination is physically
realizable, that the declared intervals contain the real robot, or that they have a
statistical coverage level. Parameter identification, calibration, actuator feasibility,
feedback, collision safety, hardware approval, and execution authority remain false.
