# Round 521 preregistration: promoted model-artifact registration

## Objective

Bind an ABI v184 research-promotion result to one immutable, portable model artifact
and its state/action/schema compatibility contract without activating that artifact in
a runtime or authorizing physical execution.

## Scientific and product necessity

Evidence promotion is not useful to an integrating robotics company unless it names
the exact model artifact, training configuration, data lineage, and interface schema
to which the evidence applies. A filename, mutable registry tag, or architecture name
is insufficient: artifact substitution could otherwise inherit evidence it never
earned.

## Planned artifact manifest

The presealed manifest will bind the model artifact and format version, training
configuration, dataset manifest, canonical world-state schema, canonical action
schema, numerical precision, deterministic-inference declaration, embodiment
capabilities, producer provenance, and exact ABI v184 certificate identity.

## Preregistered gates

1. bind ABI v184 certificate and summary by exact content identity;
2. require complete eligible research promotion for every registered stratum;
3. bind model, training configuration, and dataset manifests independently;
4. bind state and action schemas without treating an adapter declaration as semantic
   equivalence proof;
5. reject mutable tags, zero identities, artifact swaps, schema swaps, and mixed-run
   manifests;
6. preserve blocker and stratum semantics exactly;
7. distinguish unavailable artifacts from output-capacity abstention;
8. reject reserved fields, aliases, mutation, and partial manifests atomically;
9. remain byte-deterministic; and
10. deny deployment, controller, runtime, hardware, safety, policy, and execution
    authority.

## Controls

The positive control will register one immutable mock artifact against the exact Round
520 certificate. Artifact-swap and state/action-schema-swap controls retain readable
metadata while changing one content identity. A blocker control uses the Round 520
unrelated-blocker certificate and requires completed non-registration, not abstention.

## Claim boundary

Passing will establish that a promoted evidence record identifies one portable model
candidate and interface contract. It will not prove the artifact works on an unseen
robot, is safe, meets real-time requirements, or may be loaded into a controller.

