# Round 13A Independent Virtual Runtime Deployment

Date: 2026-08-09

## Decision

Round result: **9/9 PASS**  
Accepted boundary: **package-verified, process-isolated virtual deployment in
the reference process and the third-party PyBullet physics engine**  
Full Round 13 status: **in progress; hardware/HIL evidence is absent**  
Project completion: **false**

## Runtime Boundary

`runtime/independent_runtime.py` is a standalone standard-library JSON-lines
service. It imports no `worldmodel` implementation. Before initialization it
verifies the complete exported package file set and every SHA-256 hash, then
checks manifest, recipe, feature, checkpoint, safety, and simulation-eligibility
compatibility. The independent runtime reproduces 16 core predictions with
maximum disagreement (5.55\times10^{-17}) m.

The same protocol runs in shadow mode (proposals logged, zero commands
executed) and active mode. Every event is linked through a SHA-256 audit chain.
A verified candidate package can be staged and rolled back; a corrupted package
is rejected both at startup and hot-stage time without replacing the active
package.

## Independent Safety And Performance

The named safety owner is `independent-runtime-safety-controller`, not the
learned model. A 2 ms watchdog with an injected 8 ms delay issues a safe stop,
as does a projected workspace violation. Both commands remain unexecuted. The
runtime refuses hardware targets, incompatible protocols, and model-owned
safety.

Across 106 nominal reference-process proposals:

- median inference latency: approximately 0.20 ms;
- p95 latency: approximately 0.34 ms against a 5 ms acceptance bar;
- maximum latency: approximately 0.49 ms;
- peak process RSS: approximately 16.70 MB against a 64 MB bar;
- safety stops: zero;
- held-out task success: four of four.

Timing and memory are measurements on this development computer, not guaranteed
edge-device performance.

## Third-Party Physics Domain Shift

`simulators/pybullet_planar_bridge.py` runs PyBullet in DIRECT mode in a
separate process. Unlike the designed reference law, PyBullet owns sphere
collision resolution. The first attempt exposed sideways deflection and failed
both pushes. The checkpoint was not retrained. Instead, the runtime contract
was expanded with a declared `contact_geometry` descriptor and the planner
learned an engineered embodied strategy: separate from a misaligned contact,
approach behind the object relative to the goal, then push conservatively.

With the unchanged run `33f5ef7c796b20fc`, all four trials succeed. Reference
pushes take 36 and 40 steps; PyBullet pushes take 73 and 87 steps, showing a
large real domain cost rather than false equivalence. PyBullet is configured as
a quasi-static planar manipulation bridge: its solver owns contact, while
object momentum is damped between 240 Hz controller substeps.

## Honest Boundary

This is genuine third-party virtual physics integration, but not a robot,
hardware-in-the-loop trial, ROS deployment, production controller, collision
safety system, force-limited safety case, or certification. The planner's
contact-pose logic is engineered, and evaluation has four frozen episodes.
The full Round 13 gate remains open until an independently safety-owned hardware
or HIL path produces recorded closed-loop trials.

## Artifacts

- `runtime/independent_runtime.py`: isolated inference/runtime service.
- `src/runtime.py`: process client.
- `simulators/pybullet_planar_bridge.py`: PyBullet bridge.
- `configs/round13_runtime.json`: frozen budgets and gates.
- `experiments/13_virtual_runtime_harness.py`: nine-case Gauntlet.
- `data/round-13-virtual-runtime.json`: machine evidence.

