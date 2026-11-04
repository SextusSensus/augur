# Round 404: content-addressed certificate arena

## Result

**PASS.** ABI v68 replaces ABI v67's repeated embedded branch-family certificates with a
compact topology receipt and typed references to independently replayed ABI v66 objects.
It preserves both valid and abstaining tree semantics.

## Evidence

- each arena object is replayed through ABI v66 and byte-compared before admission;
- a deterministic content ID is recomputed over the replayed certificate bytes;
- node references bind content ID, object kind, and object ABI;
- every reference resolves exactly once and every arena entry is used;
- parent-target/child-source continuity remains byte exact after resolution;
- ABI v67 edge accounting is preserved: every transition is used exactly once as a child
  edge or explicit leaf;
- valid-tree status, acceptance, topology, depth, horizon, edge order, and leaf order match
  the fully materialized ABI v67 receipt;
- an authentic abstaining tree produces the same status and acceptance as ABI v67;
- checksum mismatch, wrong kind, dangling reference, unused entry, duplicate content
  identity, and common-clock mismatch fail atomically;
- no runtime activation, hardware approval, command delivery, or execution authority;
- package 0.68 advertises ABI v68; native/C17 suite passes 71/71.

Implementation: `native/worldmodel_certificate_arena.cpp`. Verifier:
`experiments/404_certificate_arena_harness.py`. Machine receipt:
`data/round-404-certificate-arena.json`.

## Resource accounting

For the Round 403 two-node/four-edge fixture on x64:

| Representation | Bytes |
|---|---:|
| ABI v67 fully embedded certificate | 2,351,272 |
| ABI v68 compact certificate | 944 |
| ABI v68 arena entries, node references, and leaf references | 216 |
| External ABI v66 replay certificates still required during validation | 587,600 |

The compact receipt is about 0.04% of the materialized ABI v67 certificate. This is a
reduction in persistent/transport receipt size, not elimination of replay evidence or its
lifetime requirements.

## Integrity and portability disclosure

The content ID is 64-bit FNV-1a. It is an accidental-corruption/in-process identity check,
not a cryptographic collision-resistance claim. Exact replay and byte comparison establish
certificate validity. The checksum currently covers native struct bytes, so identity is
ABI-, padding-, floating-representation-, alignment-, and endianness-dependent. External
pointers are non-owning and must remain valid for the complete call.

## Claim boundary

ABI v68 does not provide a portable wire format, cryptographic trust, external lifetime
management, arbitrary-certificate compression, unknown-branch discovery, path choice,
hardware approval, command delivery, or execution authority.

