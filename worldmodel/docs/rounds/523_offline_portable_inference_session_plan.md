# Round 523 preregistration: offline portable inference session

## Objective

Compose the exact ABI v185 registered model artifact and an ABI v186 conformant
embodiment adapter into one deterministic, offline state-to-action inference session.
The session will demonstrate the company plug-in path without actuator transport,
hardware access, a safety claim, or a trained production model.

## Planned contract

The presealed session request will bind:

- exact registration, model-manifest, conformance-certificate, and adapter identities;
- immutable runtime-provider, model-loader, tensor-layout, and numerical-mode identities;
- one source-state snapshot and its canonical mapped state;
- bounded memory/input state carried explicitly between steps;
- deterministic model-input and model-output tensor receipts;
- canonical action proposal and adapter-mapped target action;
- robot, simulator, hardware-in-loop, or virtual target class; and
- offline-only transport policy with every execution authority field fixed to zero.

## Preregistered gates

1. require exact eligible ABI v185 registration and conformant ABI v186 adapter;
2. bind all runtime, loader, tensor, snapshot, memory, and transcript artifacts by
   content identity before evaluation;
3. reconstruct source-to-canonical state mapping from the sealed adapter;
4. invoke only a fixed deterministic offline model-provider callback contract;
5. reconstruct canonical-to-target action mapping and enforce declared finite bounds;
6. reproduce byte-identical transcripts for identical robot and virtual inputs;
7. detect changed state, memory, model output, tensor layout, adapter, or target class;
8. complete blocked registration or nonconformant adapter cases without a session;
9. distinguish unavailable model/provider artifacts from output-capacity abstention;
10. reject mutable, mixed-run, resealed, reserved, partial, and aliased inputs atomically;
11. prohibit network, device, actuator, controller, and hardware handles in the ABI; and
12. deny semantic correctness, causal sufficiency, real-time, safety, deployment,
    policy, controller, hardware, and execution authority.

## Controls

The positive controls will run one robot and one virtual target through the same
canonical tensor contract and a small deterministic reference provider. Negative
controls will perturb each join and each transcript stage independently. A provider
that returns NaN, the wrong tensor shape, an out-of-bounds action, or nondeterministic
bytes must fail closed.

## Claim boundary

Passing will prove only deterministic offline composition of already registered and
conformant artifacts. It will not show that the reference provider is intelligent or
trained, that its predictions are physically correct, that deadlines are met, or that
any action may be executed. Training and learned-model quality remain separate work.
