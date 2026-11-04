# Round 421 preregistration: canonical ordered hybrid-sequence layer

## Objective

Canonicalize logical ABI v65 ordered hybrid sequences over one to eight canonical ABI v84
transition children without changing the sufficient logical receipt.

## Gates

1. encode active sequence policy/provenance, common identities, ordered transition/mode/time
   tuples, aggregate times/horizon, and one ABI v84 digest per transition;
2. bind all children in exact order and reject reordering or omission;
3. recompute strict time ordering, maximum horizon, uniqueness, adjacency, continuity,
   common identities, cycle policy, and abstention propagation;
4. reproduce valid two-transition, allowed-cycle, and component-abstention receipts;
5. reject duplicate, equal-time, broken-adjacency, forbidden-cycle, identity, summary, and
   child-digest tampering;
6. reject malformed/inactive/count/capacity failures atomically;
7. report parent, expanded-tree, and content-addressed-DAG sizes separately;
8. expose deterministic C17/package ABI v85 and pass the complete dependency suite;
9. preserve no runtime, hardware, or execution authority.

## Claim boundary

Passing will establish portable composition through logical ABI v65 for bounded supplied
sequences of at most eight resets. It will not explore branches, prove coverage, detect
events, control hardware, or authorize deployment.

