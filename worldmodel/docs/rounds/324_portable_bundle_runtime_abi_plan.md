# Round 324 preregistration: portable bundle runtime ABI

Round 323 creates a bundle; Round 324 must make consumption independent of the
research modules. Define a small versioned runtime ABI that loads canonical JSON,
verifies the bundle and every section hash, selects one exact
device/version/regime/embodiment group, and emits a typed immutable runtime
configuration.

The runtime configuration must expose units and world frame, orientation-noise
and angular-jerk bounds, calibration IDs, reference provenance, drift parameters,
label-ledger parameters, state-field requirements, and the proposal-only/
non-authorizing boundary. It must never select a nearest group, silently convert
units, or accept unknown schema versions. Unsupported or alarmed groups abstain.

The sealed harness must test:

1. loading from canonical bytes without importing calibration/training modules;
2. exact supported-group selection and unsupported-group abstention;
3. rejection of tampered sections, bundle ID, units, frame, and schema version;
4. canonical runtime-configuration bytes and cross-process deterministic replay;
5. compatibility of required state fields with the shared robotics state contract;
6. direct consumption by the bounded-jerk safety entry point;
7. bounded startup work/memory and no writes during load;
8. explicit proposal-only, hardware-false, execution-false authority.

Passing may establish a portable Python reference ABI for verified bundle
consumption. It cannot establish other-language equivalence, real-time deadlines,
hardware safety, deployment approval, or authority.

