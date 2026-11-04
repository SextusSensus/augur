# Round 331: cross-toolchain native SDK package

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-331-cross-toolchain-native-sdk-package.json`.

## Package implementation and evidence

The native filter now has an offline CMake `0.1.0` package with build-tree and
install-tree targets, installed public header, shared library, import library,
version/configuration files, and machine-readable metadata. The example C17
consumer copies the resolved runtime library beside its executable, so it runs
without manual `PATH` modification.

Release and Debug Ninja builds under MSVC `19.44.35228.0` configure, compile, and
pass four CTests. Two independent Release installations have byte-identical
eight-file manifests. A copied installation under a path containing spaces, with
its public header made read-only, configures and runs a clean external consumer
without source-tree paths in installed CMake files.

Build-tree and relocated install-tree consumers return the same two-action
result: one admissible action, one blocked action, obstacle witness `101`, and two
evaluated pairs. Debug and Release outputs are exact. The installed DLL is
`30,720 bytes`; sampled relocated process load/run time is `5.682 ms` median and
`18.921 ms` p99. Repeated in-process calls measure `7 us` at the available timer
resolution. These are empirical measurements, not WCET evidence.

## Toolchain boundary

MSVC x64 is the only locally available C/C++ compiler and is tested. GCC and
Clang are explicitly recorded as unavailable. The title describes the package's
toolchain-facing objective; it does not imply that unavailable toolchains passed.

## Claim boundary

This establishes an offline relocatable SDK on MSVC x64. It does not establish
GCC/Clang or non-x64 portability, articulated-body semantics, ROS2/DDS behavior,
hard real-time execution, hardware safety, deployment approval, or authority.
