# Round 331 preregistration: cross-toolchain native SDK package

Round 330 proves the C ABI only through direct MSVC commands. Create a conventional
CMake SDK package that builds, installs, discovers, and consumes the shared library
without changing the ABI or proposal semantics.

The package must provide namespaced CMake targets, build-tree and install-tree
consumption, public include installation, shared-library export definitions,
architecture/toolchain metadata, semantic and ABI versions, and an offline
consumer example. Generated build/install artifacts must stay outside source or
in explicitly ignored build directories. No dependency may be fetched from the
network.

The sealed harness must test:

1. clean configure/build/test/install/consumer cycles using every locally available
   independent C/C++ toolchain, with unsupported toolchains reported rather than
   implied;
2. build-tree and relocated install-tree C17 consumers reproduce Round 330
   decisions, witnesses, margins, ordering, error codes, and authority;
3. installed header bytes and exported symbol set match the declared package;
4. package version, ABI version, architecture, compiler, linkage, units, frames,
   capacities, and proposal-only status are machine-readable;
5. debug and release configurations do not change semantic outputs;
6. paths containing spaces, read-only installed headers, and clean consumer trees
   work without source-tree leakage;
7. warning-clean builds, tests, deterministic package manifests, binary/hash
   evidence, and empirical build/load/call timing distributions;
8. no network, ROS, training, calibration, hardware, or execution dependency;
9. Round 330 ABI layouts and Round 329 all-pairs semantics remain unchanged.

Passing may establish a relocatable reference native SDK for the tested local
toolchains and architecture. It cannot establish portability to unavailable
platforms, ROS2/DDS behavior, hard real-time execution, hardware safety,
deployment approval, or authority.
