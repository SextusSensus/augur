# Round 330: versioned native C action-filter ABI

## Result

Accepted: **PASS, 11/11 preregistered gates**.

The sealed artifact is
`data/round-330-versioned-native-c-action-filter-abi.json`.

## ABI implementation and evidence

The native proposal filter is exposed through two unmangled C symbols:
`wm_action_filter_abi_version` and `wm_filter_actions`. The public header contains
only fixed-width C types, explicit version and structure-size fields, enumerated
units and frames, caller-owned buffers, declared capacities, and stable status
codes. It contains no STL, compiler-owned boolean, ROS, training, or calibration
dependency.

On the declared MSVC x64 ABI, configuration/action/obstacle/result/summary sizes
are `80 / 64 / 224 / 48 / 40 bytes`, with alignments `8 / 8 / 8 / 8 / 4`.
A separately compiled C17 consumer reproduces one admissible and one blocked
Round 329 action, the blocking obstacle, margins, order, and pair counts.

Input snapshots and caller guard sentinels remain unchanged. Thirteen null,
version, size, capacity, non-finite, duplicate-ID, missing-input, and alias vectors
return stable errors without modifying output buffers or summaries. Independent
calls and fresh processes replay exactly. The DLL is `223,744 bytes`; the C
consumer is `144,896 bytes`. Repeated two-action/one-obstacle calls measure
`6,000 ns` at both sampled median and p99, limited by the consumer timer's
resolution. This is not a WCET result.

## Claim boundary

This establishes a versioned native C boundary on the declared MSVC x64 toolchain.
It does not establish binary-layout identity on other architectures/toolchains,
packaging/install behavior, ROS2/DDS behavior, hard real-time execution, hardware
safety, deployment approval, or authority.
