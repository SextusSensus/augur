# Round 623 independent floating-articulated physics-engine validation: sealed progress

Status: sealed on 2026-08-17  
Subject ABI: v269

The plan is preregistered. PyBullet is available locally and the first independent
process probe passes. The worker imports no WorldModel implementation, consumes a
frozen unit/frame-bearing JSON protocol, and emits analysis-only JSON with protocol
SHA-256 and engine API provenance.

## Verified slices

- Free-base constant force and torque reproduce the analytical terminal velocities:
  0.2 m/s translation and 0.2 rad/s rotation after 0.1 s. PyBullet's fine-step
  position is 0.0100417 m rather than ABI v269's one-step semi-implicit 0.02 m,
  preserving the integrator distinction instead of claiming exact trajectories.
- The floating one-prismatic engine fixture independently returns base velocity
  -0.05 m/s and relative joint velocity 0.15 m/s, matching ABI v269 to floating-point
  precision. Total measured linear momentum is below 1e-16 kg m/s.
- The floating one-revolute fixture produces opposite base and relative-joint angular
  motion and total linear momentum below 1.4e-4 kg m/s at the current step size.
- Proper 90-degree frame rotation maps the free-base x response to y in both systems;
  simultaneous joint-axis/action sign reversal preserves physical base motion and
  reverses only the coordinate velocity.
- Two ABI half steps preserve terminal velocity and reduce position disagreement with
  PyBullet's 240 fine steps relative to one coarse ABI step.
- Removing terminal support changes both the base and terminal-link future in both
  systems. The supported cases emit positive normal response and no execution authority.
- A nonzero-friction sliding support produces tangential impulse within the Coulomb
  cone and reduces terminal slip in both systems.
- Two simultaneous orthogonal supports remain nonpenetrating and preserve base and
  terminal-link results when their creation/storage order is reversed. PyBullet's
  maximum cross-order numerical difference remains below the preregistered 2e-9 bound;
  ABI v269 is identical at 1e-12.
- Scenario-array reversal preserves every result by stable scenario identity.
- Malformed/nonfinite engine protocol, tampered protocol identity, unsupported native
  scenario, and an injected process timeout all fail without producing accepted evidence.
- The automated cross-engine harness passes 19/19, including injected crash and
  tolerance-failure detection. Running against the build-tree and installed runner
  produces byte-identical evidence SHA-256
  `9C0462E1735FBFE0E876391E69C334287FDF35BBFF03EF338DE6735C4B2C78C9`.
- The frozen protocol SHA-256 is
  `EFD9C378F63B61E20CDDC0CCDEF2ADFD77C0873C8853CD7BA512AD1A3217718A`;
  its deterministic engine result SHA-256 is
  `4011148938F0B19E8CE7CF663DC64DEE50DC99D7A63DE8BEFF29C9F9F346E419`.
- Every result explicitly sets `execution_authorized` false.

The strict warning-as-error full build passes. The registered Round 623 test passes
inside the complete 382/382 regression suite in 826.55 seconds. The installed runner
passes from the relocatable package; all 268 public headers match source, nine source
headers remain internal, and metadata reports package 2.28.0 / ABI v269.

## Seal audit

- Gates 1-3: process independence, analytical free-base response, prismatic exact
  velocity coupling, revolute sign/interval coupling, and refinement pass.
- Gates 4-6: support deletion changes base and terminal link; unilateral one/two
  contact, nonzero friction, frame, axis, order, and refinement gates pass.
- Gates 7-8: unit/frame/time/identity/hash/engine provenance is explicit; malformed,
  nonfinite, tampered, unsupported, crash, timeout, and tolerance failures are caught.
- Gate 9: deterministic replay, installed runner, build/install evidence parity,
  predecessor ABI v269 tests, strict build, package parity, and 382/382 regression pass.

Score change: scientific direction 97% -> 98% (+0.05), embodiment adapters 78% ->
80% (+0.10), and simulator/hardware integration 38% -> 48% (+0.50). Overall moves
from 86.57% to **87.22%** (public shorthand 87%). No hardware, safety-integrity, or
training credit is awarded; actual training remains 2%.

This establishes independent third-party virtual-physics agreement only for the
frozen floating rigid-mechanism family. It does not establish HIL, real robots, ROS 2,
real sensors, calibrated parameters, real-time guarantees, safety integrity,
controller authority, arbitrary URDFs, deformables, or sim-to-real generalization.
