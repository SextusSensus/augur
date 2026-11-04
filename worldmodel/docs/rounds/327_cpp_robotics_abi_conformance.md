# Round 327: C++17 robotics ABI conformance

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-327-cpp-robotics-abi-conformance.json`.

## Native implementation and evidence

The independent C++17 source includes its own canonical JSON parser and SHA-256,
uses no Python/JavaScript/ROS/calibration runtime, and builds under MSVC with
`/W4 /WX`. It reproduces the Python/JavaScript configuration ID
`0bba13e7...159581b`, exact safety bounds, supported/unsupported/missing-state
outcomes, four integrity vectors, and five JSON edge vectors.

Standard-layout adapter sizes are:

- Robot state: `128 bytes`.
- Obstacle state: `568 bytes`.
- Action proposal: `120 bytes`.

The sealed native binary is `401,920 bytes`, starts in `90.70 ms`, and has sampled
peak RSS `13,815,808 bytes`. Its output is deterministic, proposal-only,
hardware-false, and execution-false.

## Claim boundary

This establishes Python/JavaScript/C++17 configuration conformance and a
ROS2-neutral data shape. It does not provide a ROS2 package, DDS behavior, a
native bounded-safety algorithm, hard real-time guarantees, hardware safety,
deployment approval, or authority.

