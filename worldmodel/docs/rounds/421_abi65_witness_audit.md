# Round 421 ABI v65 witness-sufficiency audit

## Result

**SUFFICIENT.** Logical ABI v65 already retains each complete active ABI v64 transition
certificate, ordered transition/source-mode/target-mode/event-time tables, cycle policy,
sequence provenance, common identities, first/last event time, and total horizon.

These witnesses are sufficient to reproduce:

- strict event-time ordering and maximum-horizon checks;
- transition and event-sample uniqueness;
- adjacent mode and exact target-to-source certificate continuity;
- candidate/action-space, clock, embodiment, and state consistency;
- acyclic versus cycles-allowed policy;
- component abstention propagation.

Inactive transition slots are fixed-capacity zeros in the logical receipt. No logical ABI
v65 correction is required before canonicalization.

## Canonical consequence

Canonical ABI v85 may encode only the active ordered summary tuples plus one typed ABI v84
digest per transition. Its resolver must receive all ordered children, bind every digest,
recompute the sequence invariants, and reconstruct the fixed-capacity logical receipt.

