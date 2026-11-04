# Round 525 preregistration: offline shared-library plug-in loader

## Objective

Load one ABI v188-conformant company provider from a content-addressed local shared
library, resolve one versioned entry symbol, obtain its immutable function table, run
the bounded smoke transcript, and unload it exactly once. No search path, network,
device, actuator, controller, or hardware access is permitted.

## Planned bundle and loader contract

The presealed bundle manifest will bind:

- exact ABI v188 conformance certificate and descriptor identities;
- shared-library bytes, file length, SHA-256, platform triple, architecture, and ABI;
- exact symbol `wm_provider_plugin_get_table_v1` and calling convention;
- dependency manifest and a fixed offline dependency allowlist;
- canonical bundle root and relative library path with no traversal or indirection;
- expected function-table identity and provider binary identity;
- loader implementation, toolchain, and operating-system policy identities; and
- load, resolve, smoke, destroy, table release, and unload event receipts.

## Preregistered gates

1. bind every predecessor, bundle, binary, path, dependency, loader, policy, and table
   artifact by exact identity before loading;
2. verify file length and SHA-256 immediately before and after the session;
3. reject absolute paths, traversal, links/reparse indirection, mutable files, and
   bundle-root escape;
4. require exact platform, architecture, calling convention, and ABI compatibility;
5. permit exactly one versioned entry symbol and reject missing/ambiguous symbols;
6. compare the returned table and descriptor identities to ABI v188 evidence;
7. perform load-resolve-inspect-create-reset-infer-destroy-release-unload in order;
8. reproduce robot and virtual smoke transcripts before unload;
9. reject altered bytes, dependencies, paths, symbol, table, lifecycle, or receipts;
10. verify exactly-once unload and reject post-unload table use in the harness;
11. distinguish unavailable library from loader/result-capacity abstention;
12. prohibit directory search, environment-based resolution, network, device,
    actuator, controller, and hardware access; and
13. deny sandboxing, process isolation, trained quality, semantic physics, causality,
    real-time, safety, deployment, policy, and execution authority.

## Controls

Positive controls will build local robot and virtual test plug-ins exporting only the
versioned entry symbol. Negatives will alter the binary, path, architecture, symbol,
dependency declaration, returned table identity, event order, and unload receipt.

## Claim boundary

Passing will prove only bounded offline loading of the local test library and exact
ABI handshake. In-process native code is not sandboxed; this round will not claim
malicious-code containment, production-model quality, safety, real-time behavior,
deployment approval, or permission to execute physical actions.
