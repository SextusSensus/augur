# Round 412 preregistration: canonical embodiment-axis mapping layer

## Objective

Canonicalize ABI v56 embodiment-axis mapping as a typed parent of canonical ABI v75,
binding logical physical intent axes to an embodiment manifest without device execution.

## Contract

Encode status, active dimension, interface revision, mapping/manifest identities,
embodiment and schema, candidate/action space, and dimension-ordered tuples
`(channel_id, unit, value_bits, lower_bits, upper_bits)`, plus child tuple

`(kind=typed_action_intent, logical_abi=55, canonical_abi=75, id=H(E_55(intent)))`.

For materialized children, mapping is a bijection over every logical axis, channels are
unique, modes and units match, limits are finite closed intervals, and values determine
valid-versus-abstained status. Manifest input order must not alter canonical identity.
Upstream abstention yields the unique zero-dimensional mapping receipt.

## Gates

1. replay and byte-bind valid boundary, interior, out-of-limit, permuted-manifest, and
   upstream-abstention ABI v56 receipts;
2. recompute and bind the canonical ABI v75 child digest;
3. enforce logical-axis/channel bijection, dimension, mode and unit linkage;
4. validate finite ordered closed limits and recompute within-limit status;
5. bind revision, manifest provenance, embodiment, schema, candidate and action space;
6. exclude inactive capacity and prove manifest-order-independent canonical identity;
7. prove decode-resolve-encode idempotence and independent-allocation equality;
8. reject wrong child, malformed, duplicate, NaN/infinite and capacity failures atomically;
9. report variable parent and complete descendant graph byte sizes;
10. deterministic C17/package API with I/O and execution authority false.

## Claim boundary

Passing will establish canonical ABI v56 over ABI v75 through v70. It validates a supplied
manifest mapping; it will not discover hardware, calibrate axes, open device I/O, approve
hardware, deliver commands, or authorize execution.
