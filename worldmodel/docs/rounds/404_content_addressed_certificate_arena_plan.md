# Round 404 preregistration: content-addressed certificate arena

## Objective

Replace repeated nested hybrid-tree evidence with a bounded content-addressed arena and
typed references while preserving exact replay, byte identity, topology, and abstention
semantics.

## Mathematical contract

Let each immutable certificate blob `b` have a supplied digest `H(b)` and typed identity
`(abi, kind, H(b))`. A reference is valid only when it resolves to exactly one arena entry
of the expected kind and ABI and independently recomputed content equality holds. Shared
sources may be stored once and referenced many times; distinct evidence may never alias.

Tree validation over references must be observationally equivalent to ABI v67 validation
over fully materialized certificates:

`validate(materialize(arena, tree_refs)) = validate_v67(full_tree)`.

## Gates

1. define fixed-capacity typed entries and non-owning index references;
2. replay and byte-bind every stored ABI v64/v66 object before admitting it;
3. reject duplicate identities with unequal bytes and references with wrong type or ABI;
4. require every reference to resolve exactly once and forbid dangling entries;
5. validate exact parent-target/child-source continuity through resolved objects;
6. preserve the ABI v67 exactly-once edge/leaf accounting and abstention result;
7. demonstrate byte-identical logical tree semantics against full materialization;
8. report arena bytes, reference bytes, materialized bytes, and measured reduction without
   claiming compression of arbitrary evidence;
9. deterministic C17/package surface, bounded memory, and false execution authority;
10. disclose hash-collision, digest-trust, lifetime, endianness, alignment, and capacity
    limits.

## Claim boundary

Passing will establish exact bounded deduplication for supplied supported certificate
types. It will not make arbitrary trees small, prove cryptographic collision resistance,
manage external memory lifetime, discover physical branches, choose paths, approve
hardware, deliver commands, or authorize execution.

