# Round 330 preregistration: versioned native C action-filter ABI

Round 329 is a native executable with internal C++ records. Expose its proposal
filter through a versioned, language-neutral C ABI suitable for robotics runtime
adapters without adding middleware or command authority.

The ABI must use `extern "C"`, fixed-width scalar types, explicit struct size and
ABI version fields, caller-owned input/output arrays, declared capacities, stable
status codes, no exceptions across the boundary, and no STL types in public
headers. Configuration, state, action, obstacle, witness, units, frames, and
proposal-only authority fields must be explicit. Insufficient output capacity,
unknown versions, truncated/oversized structures, null pointers, aliasing that
violates the contract, and partial evaluation must fail closed.

The sealed harness must test:

1. a separately compiled C17 consumer reproduces Round 329 decisions, margins,
   witnesses, ordering, and pair counts;
2. exact public struct sizes, offsets, widths, alignment, version, and status-code
   values on the declared x64 ABI;
3. caller-owned buffer sentinels prove bounded writes and no mutation of inputs;
4. null, capacity, version, size, non-finite, duplicate-ID, missing-configuration,
   and alias violations fail closed without partial admissibility;
5. repeated calls, multiple independent contexts, and fresh-process replays are
   deterministic apart from explicitly excluded timing;
6. the public header contains no C++, STL, compiler-owned boolean, implicit unit
   conversion, ROS, training, or calibration dependency;
7. warning-clean DLL and C consumer builds, symbol inspection, binary bounds, and
   empirical call-overhead/timing distributions;
8. direct preservation of Round 329 all-pairs semantics and Round 327 selected
   configuration bound;
9. proposal-only, hardware-false, execution-false authority.

Passing may establish a portable reference C boundary for native proposal
filtering on the declared toolchain and architecture. It cannot establish ABI
identity on untested platforms, ROS2/DDS behavior, hard real-time execution,
hardware safety, deployment approval, or authority.
