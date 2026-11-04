# Round 525: offline shared-library plug-in loader

## Result

**PASS.** ABI v189 loads an ABI v188-conformant test provider from a
content-addressed local shared library, resolves the single versioned entry symbol,
runs the bounded provider smoke session, releases all local references, and unloads
the library. Robot and virtual targets pass every focused gate, and the complete
native suite passes **192/192**.

## Loader contract

The immutable bundle binds the predecessor conformance and descriptor identities,
provider binary and table identities, file length and SHA-256, platform,
architecture, calling convention, canonical root, relative path, exact symbol,
declared dependencies and allowlist, and loader/toolchain/policy identities.

The successful receipt contains exactly six ordered events:

1. load;
2. resolve the exact `wm_provider_plugin_get_table_v1` symbol;
3. validate the returned table;
4. run the complete ABI v188 smoke transcript;
5. release the local table reference; and
6. unload exactly once.

No table pointer or OS library handle crosses the call boundary.

## Controls

- File length and SHA-256 are verified immediately before and after use.
- The root must already be canonical; the library path must be relative, contained,
  traversal-free, and not a final-component symbolic link.
- Digest, length, platform, architecture, dependency, traversal, absolute-path,
  symbol, and missing-file controls all fail closed without loading the library.
- Malformed predecessor, descriptor, bundle, reserved-field, and aliased-output
  requests reject atomically without output mutation.
- Library unavailability and insufficient receipt capacity remain distinct
  abstentions.
- Robot and virtual sessions reproduce the sealed ABI v188 behavior.

## Verification

- focused report: `data/round-525-offline-shared-library-plugin-loader.json`;
- focused harness: `experiments/525_offline_shared_library_plugin_loader_harness.py`;
- complete native suite: 192/192 passed;
- installed CMake SDK: external C consumer configured, compiled, linked, and ran;
- source/installed ABI v189 header SHA-256:
  `2C7CF7D76F21053BA3D35C4C6C61861908BBD0204DF511A7BEEFC0381415E1F2`.

## Claim boundary

Passing proves bounded offline in-process loading of the local test provider and its
exact ABI handshake. The dependency set is a manifest declaration checked against a
fixed allowlist; it is not yet derived from the binary import table. Path checks do
not yet establish a complete Windows reparse-point audit for every root component.
In-process native code is not contained. This result proves no sandbox, process
isolation, production-model quality, semantic physics, causality, real-time behavior,
safety, deployment readiness, external transport, policy authority, or permission to
execute a physical action.
