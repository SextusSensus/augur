# Round 500 preregistration: presealed multi-endpoint acceptance-suite audit

## Objective

Combine multiple ABI v163 boundary-attainment results into one presealed evaluation
suite without allowing failed robotics tasks, physical regimes, or embodiments to
be omitted after evaluation. This elevates the self-service workflow from one
statistical endpoint to a complete, auditable benchmark manifest.

## Scientific object

Let the sealed suite contain ordered endpoint identities `E_0,...,E_(K-1)`, each
bound to exactly one ABI v163 certificate and summary. For endpoints declared
required before evaluation,

```text
suite_attained = AND over all required i of E_i.valid_positive_result.
```

Every valid negative must remain visible in its original manifest position. An
overall negative suite is a completed scientific result, not an abstention.
Optional endpoints, if supported later, must have their role sealed and cannot be
promoted to required or used to replace a failed required endpoint.

## Required ABI resolution

ABI v164 will consume one presealed suite manifest and a complete ordered collection
of ABI v163 certificate/summary pairs. Each manifest entry will include an endpoint
ID, task ID, physical-regime identity, embodiment identity, role, expected join
identities, and seal. Round 500 will initially permit only required endpoints so
suite semantics remain unambiguous.

## Preregistered gates

1. content-bind the entire ordered endpoint manifest, every ABI v163 certificate and
   summary, endpoint/task/regime/embodiment identities, roles, suite identity,
   provenance, and seal;
2. require unique endpoint IDs and canonical deterministic ordering;
3. require exactly one accepted complete ABI v163 result for every manifest entry;
4. reject missing, duplicated, additional, reordered, or substituted endpoints;
5. preserve every endpoint's positive or valid-negative result and exact upstream
   identity;
6. set `suite_attained` only when every required endpoint is positive;
7. preserve any failed required endpoint as a completed valid-negative suite and
   expose the complete failure index set;
8. return distinct accepted abstentions for unavailable upstream joins and
   insufficient certificate capacity;
9. reject edited upstream objects, role changes, identity mismatch, hidden fields,
   overflow, and aliases, and prove byte determinism;
10. deny multiplicity control, benchmark representativeness, general robotics
    competence, training success, future performance, transport, causality, safety,
    hardware, controller, policy, and execution authority.

## Planned fixtures

Use two sealed endpoints representing two distinct task/regime/embodiment identities.
The all-positive fixture must yield `[positive, positive]` and `suite_attained=true`.
The mixed fixture must yield `[positive, valid-negative]`, retain failure index `1`,
and complete with `suite_attained=false`. Permutation, omission, duplication, and
post-seal replacement must be rejected.

## Claim boundary

Passing will establish only the conjunction of the finite endpoint results named in
the sealed manifest. It will not prove that the endpoint collection represents all
robotic environments, bodies, dynamics, tasks, or safety conditions, and it will
not authorize deployment or physical action.
