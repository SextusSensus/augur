# Round 626 live multisensor environment-state ingestion: sealed progress

Status: sealed on 2026-08-17  
Predecessors: sealed Rounds 624-625  
Boundary: structured nonvisual telemetry from a virtual producer

## Verified slices

- The frozen protocol and exact-field schema define encoder, IMU, contact, and
  proximity/object frames with SI units, source clocks, frame IDs, sequence, SHA-256
  digest, covariance ordering, fusion rules, age/skew limits, and zero authority.
- A separately executing producer emits all four streams at 100, 200, 50, and 25 Hz
  without importing the synchronizer. The synchronizer produces 30 unique atomic
  environment snapshots at 50 Hz.
- Joint/base/contact state and persistent object ID, position, velocity, extent,
  visibility, age, covariance, and measured/propagated provenance are explicit.
  Bounded occlusion preserves identity and reappearance without inventing visibility.
- Digest corruption, nonfinite payload, non-PSD covariance, excessive clock offset
  or drift, sequence replay, missing channel, and stale dropout refuse without partial
  state mutation or snapshot-sequence advance.
- Source enumeration order and time-origin shift preserve the declared physical
  snapshot. Proper z-axis rotation transforms base/object vectors covariantly.
- Deterministic injected IMU/object noise remains inside the preregistered radius 3:
  maximum standardized residuals are 0.629251 and 0.503405. This is frozen virtual-
  population coverage, not empirical calibration.
- Constant-velocity propagation reports second-order half-step convergence with
  position-error ratio 4.06461.
- ABI v269 consumes all 30 snapshots. Twenty-five yield bounded joint-effort plans;
  five active-contact snapshots abstain to hold. Changing only the supported object
  position to violate clearance also changes the decision to hold.
- Thirty gateway shadow cycles accept the synchronized state/proposal chain, emit
  zero non-hold dispatches, expose no virtual or physical authority, and advance 30
  unique audit hashes.
- Crash, hang, oversized, malformed, and nonfinite process output are classified and
  tested for every one of the four modalities: all 20 cases produce exact gateway
  hold, zero effort, and a persistent latch.
- Source and fresh installed-package evidence are byte-identical at SHA-256
  `DC13DE9372F423E537820522F220AD93B04C0AC0B48B60D681F3891324F44957`.
  Installed producer, synchronizer, ABI bridge, runner, gateway, protocols, and schema
  execute the full focused harness.
- The strict warning-as-error Release build passes. Focused CTest passes 1/1 and the
  complete registered suite passes 385/385 in 839.04 seconds.

## Seal audit

- Gates 1-4: protocol, producer, exact validation, 30 atomic snapshots, asynchronous
  rates, object identity, bounded occlusion, and provenance pass.
- Gates 5-7: offset/drift, future/stale/skew/replay/dropout refusal, source order,
  time shift, rotation covariance, deterministic coverage, and refinement pass.
- Gate 8: the 4 modalities x 5 untrusted-process failure matrix latches exact hold.
- Gate 9: all synchronized snapshots feed ABI v269; contact and object-clearance
  observations condition plan versus abstention, behind 30 gateway shadow cycles.
- Gate 10: install, strict build, predecessor coverage, focused test, and 385/385
  complete regression pass.

Score change: perception integration 57% -> 67% (+0.50), simulator/hardware
integration 60% -> 64% (+0.20), and independent safety supervisor 58% -> 60%
(+0.10). Overall moves from 88.72% to **89.52%** (public shorthand 90%). Actual
training remains 2%.

This establishes a live device-neutral structured nonvisual telemetry-to-environment-
state boundary in reproducible virtual execution. It does **not** establish camera,
video, point-cloud, or tactile perception; learned recognition; empirical calibration;
real sensor drivers; ROS 2; HIL; network QoS; hard real time; safety rating; real-world
accuracy; or physical execution authority.
