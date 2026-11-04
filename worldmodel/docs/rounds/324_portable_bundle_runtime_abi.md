# Round 324: portable calibration-bundle runtime ABI

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-324-portable-bundle-runtime-abi.json`.

## Runtime surface

The deployment module uses the standard library plus the shared contract error;
it imports no calibration, conformal, sensor-extraction, or training module. It
accepts canonical bundle bytes, verifies every section, manifest, and bundle ID,
selects an exact device/version/regime/embodiment group, and emits canonical
immutable configuration bytes.

The selected configuration exposes world frame and units, reference provenance,
orientation-noise and jerk bounds, calibration IDs, drift and delayed-label
policies, eight required robot fields, twelve required obstacle fields, the
force/torque/gripper proposal interface, and false hardware/execution authority.

## Evidence

- Bundle/configuration sizes: `229,971 / 1,650 bytes`.
- Load plus group selection: `0.00685 s` in the sealed run.
- Cross-process configuration SHA-256 is exact; load writes no files.
- Supported group selects exactly; unsupported group abstains.
- Tampered section, identity, units, frame, or schema rejects.
- Missing `joint_velocity` produces explicit state-interface incompatibility.
- Bound `11,145,000 rad/s^3` reaches bounded-jerk safety directly and abstains.
- Source/configuration/prior hashes and non-granting authority pass.

## Claim boundary

This establishes a portable Python reference ABI. It does not establish another
language's equivalence, hard real-time performance, hardware safety, deployment
approval, or authority.

