# Round 327 preregistration: C++17 robotics ABI conformance

Implement an independent C++17 verifier against the Round 326 specification and
golden vectors. It must use no Python/JavaScript runtime and no project calibration
code. The build may use only the C++ standard library plus a vendored, hash-pinned
JSON parser if required.

The C++ public configuration must match Python/JavaScript configuration identity,
group selection, units, bounds, state fields, action interface, error taxonomy,
and authority. Add a ROS2-neutral adapter struct mapping joint positions/
velocities, pose, body velocities, contacts, obstacle belief, force, torque, and
gripper proposal fields without planning, dynamics, or unit conversion.

The sealed harness must test:

1. three-language bundle/configuration identity conformance;
2. all supported, unsupported, missing-state, tamper, schema, unit/frame, and JSON
   edge vectors;
3. exact native numeric safety parameters;
4. standard-layout adapter structs and explicit field/unit/frame declarations;
5. clean compiler warnings and deterministic fresh-process output;
6. bounded binary size, startup time, and peak memory;
7. no calibration/training/ROS dependency in the verifier core;
8. proposal-only, hardware-false, execution-false authority.

Passing may establish Python/JavaScript/C++17 conformance and a ROS2-neutral data
adapter shape. It cannot establish a ROS2 package, DDS behavior, hard real-time
deadlines, hardware safety, deployment approval, or authority.

