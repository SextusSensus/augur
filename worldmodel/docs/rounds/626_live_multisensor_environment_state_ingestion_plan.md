# Round 626 plan: live multisensor environment-state ingestion

Status: active; preregistered before implementation  
Predecessors: sealed Rounds 624-625  
Boundary: nonvisual structured telemetry; virtual producer first

## Objective

Build the missing live upstream boundary between independently arriving sensor
telemetry and the persistent state consumed by physical-world reasoning. Encoder,
IMU, contact, and proximity/object-track frames will arrive at different rates and
times through a process boundary. A deterministic synchronizer must validate their
identity, clocks, frames, units, covariance, freshness, and lineage; interpolate or
propagate only within declared bounds; and publish one atomic environment snapshot.

The output must contain the robot base/joint/contact state required by ABI v269 plus
persistent nearby-object identity, position, velocity, extent, visibility, age, and
uncertainty. It must explicitly distinguish measured, propagated, and unresolved
fields. A missing or contradictory safety-critical channel must produce abstention
and gateway hold rather than a fabricated complete world.

## Frozen construction

The first source is an independent virtual sensor producer so timing, truth, delay,
dropout, and corruption are controllable and reproducible. This is transport and
state-estimation evidence, not a claim that PyBullet is a real sensor. All quantities
use SI units and right-handed z-up coordinates. Every input and output is exact-field
JSON with SHA-256 payload identity and monotonically increasing per-source sequence.

Encoder frames carry joint position, velocity, and measured effort. IMU frames carry
base orientation and linear/angular velocity with covariance. Contact frames carry
bounded impulse, friction, and active-contact identity. Proximity frames carry
already-detected object IDs, position, velocity, extent, visibility, and covariance;
they do not perform images, video, point-cloud detection, or learned recognition.

## Gates

1. A frozen protocol declares modality schemas, SI units, frames, covariance order,
   clock domain, sequence, digest, age/skew limits, interpolation rules, and authority.
2. A separately executing producer emits four independent telemetry streams at
   unequal rates from one evolving virtual environment without importing the fusion
   implementation or claiming physical authority.
3. The synchronizer accepts arbitrary valid frames, rejects missing/extra/nonfinite/
   non-PSD data, and publishes an atomic state only when the declared support exists.
4. At least 30 output snapshots preserve robot and object identity across asynchronous
   updates, bounded occlusion, and reappearance; measured/propagated provenance is exact.
5. Source time offset/drift is estimated only inside the frozen bound. Excess drift,
   future data, stale data, excessive cross-channel skew, replay, reorder, and duplicate
   sequence all abstain without partial state mutation.
6. Proper world-frame rotation and time-origin shift preserve the snapshot or its
   declared covariance-equivariant form. Source enumeration order is non-semantic.
7. Sensor noise remains inside propagated covariance on the frozen deterministic
   population; half-step refinement reports convergence without claiming calibration.
8. Encoder/IMU/contact/proximity crash, hang, malformed, oversized, and nonfinite
   output become exact gateway hold plus latch. Recovery cannot silently reuse stale data.
9. A synchronized snapshot is translated into the Round 625 state contract and used
   as the authoritative next reasoning observation in a bounded virtual episode.
   Changing only a supported proximity/contact observation must change or abstain the
   declared environment-conditioned decision without bypassing the Round 624 gateway.
10. Installed producer, synchronizer, bridge, protocols, focused tests, strict build,
    predecessor audit, and the complete registered regression suite pass.

## Claim boundary

This round can establish a live device-neutral nonvisual telemetry-to-environment-state
boundary in virtual execution. It cannot establish raw perception, image/video/point-
cloud understanding, learned detection, empirical sensor calibration, real sensor
drivers, ROS 2, HIL, network QoS, hard real time, arbitrary robots, safety rating,
physical execution authority, or real-world accuracy.
