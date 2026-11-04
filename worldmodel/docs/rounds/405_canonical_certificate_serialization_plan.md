# Round 405 preregistration: canonical certificate serialization

## Objective

Define a deterministic pointer-free byte encoding for the compact ABI v68 tree receipt so
its logical identity is stable across compiler layout, alignment, and host endianness.

## Mathematical contract

For supported logical receipt `x`, define canonical encoder `E` and decoder `D` such that

`D(E(x)) = x`

and for any two supported logical receipts,

`E(x) = E(y) iff x = y`

under the declared fieldwise equality relation. Integers use fixed-width little-endian
encoding, arrays have fixed declared order, absent capacity is not serialized, and no
native pointers, padding, or uninitialized bytes enter the encoding.

## Gates

1. define versioned magic, schema ID, explicit byte order, and exact encoded length;
2. serialize every semantic ABI v68 field in a documented fixed order;
3. exclude native padding, pointers, inactive array capacity, and runtime addresses;
4. decode with bounds checks and reject truncation, extension, unknown schema, and
   noncanonical reserved encodings atomically;
5. require decode-encode byte idempotence and fieldwise equality;
6. produce identical bytes from independently allocated equivalent receipts;
7. demonstrate semantic mutations change canonical bytes and digest;
8. compute a portable content digest over canonical bytes while retaining explicit
   non-cryptographic or cryptographic algorithm disclosure;
9. deterministic fixed-buffer C17/package API, no allocation, and false execution authority;
10. disclose schema evolution, floating-point, digest collision, maximum-size, and
    cross-platform verification limits.

## Claim boundary

Passing will establish canonical serialization for supported ABI v68 compact receipts. It
will not serialize the external replay object graph, prove cryptographic authenticity,
manage storage or transport, make unsupported floating formats portable, discover physical
branches, choose paths, approve hardware, deliver commands, or authorize execution.

