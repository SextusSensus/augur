# Round 524 preregistration: portable model-provider plug-in conformance

## Objective

Turn the ABI v187 reference callback into a company-implementable provider plug-in
contract. Verify one versioned function table, lifecycle protocol, buffer-ownership
model, capability descriptor, and deterministic offline smoke session without loading
an operating-system dynamic library or exposing hardware transport.

## Planned plug-in contract

The immutable provider descriptor will bind:

- exact ABI v185 model, ABI v186 adapter, and ABI v187 session identities;
- provider binary, build toolchain, model-loader, and tensor schema identities;
- API major/minor version and exact function-table size;
- create, inspect, reset, infer, and destroy operations;
- caller-owned input/output buffers with fixed capacities and no retained pointers;
- explicit opaque state bytes owned and allocated by the caller;
- supported precision, tensor layout, state/action dimensions, and memory capacity;
- deterministic/offline capability bits and structured provider error codes; and
- zero network, device, actuator, controller, hardware, and execution capabilities.

## Preregistered gates

1. bind every predecessor, descriptor, binary, toolchain, schema, and table identity;
2. require exact ABI major and compatible preregistered minor/table size;
3. reject missing, extra, aliased, or forbidden function-table entries;
4. verify create-inspect-reset-infer-destroy order with exactly-once destruction;
5. prove caller-owned buffers and canaries are unchanged outside declared extents;
6. require no retained input/output pointers and deterministic state-byte evolution;
7. reproduce the exact ABI v187 robot and virtual smoke transcripts;
8. fail closed on provider errors, invalid state, wrong shape, NaN, overwrite,
   nondeterminism, double destroy, and use-after-destroy attempts;
9. distinguish unavailable provider binary from capacity abstention;
10. reject mutable, mixed-run, resealed, reserved, partial, and aliased artifacts;
11. prohibit OS-library loading and all external transport in this conformance ABI; and
12. deny trained-model quality, semantic physics, causality, real-time, safety,
    deployment, controller, hardware, policy, and execution authority.

## Controls

Positive controls will implement the same tiny deterministic provider behind the
versioned table for robot and virtual targets. Negative providers will independently
violate lifecycle order, buffer boundaries, state evolution, output shape, finiteness,
and determinism. The verifier will use fixed canaries and repeated reset/replay.

## Claim boundary

Passing will prove only that a provider implementation obeys the finite offline ABI
and reproduces the smoke transcript. It will not load a production model, validate
learned physical reasoning, establish process isolation, meet deadlines, or authorize
deployment or action execution.
