# Round 388 preregistration: exact recommendation receipt

## Objective

Create a proposal-only recommendation receipt for the first ABI v51 exact-semantic ranked
candidate, while preserving a strict distinction between recommendation and execution.

## Rules

1. recommend only from the exact-semantic ranking;
2. if that ranking is empty, abstain even when geometric-only candidates exist;
3. bind candidate ID, cost, unit, objective, action space, partition evidence, and
   provenance;
4. expose recommendation status but no actuator command or execution authorization;
5. replay and byte-bind ABI v51.

## Gates

1. nonempty exact ranking yields its first canonical candidate;
2. empty exact plus nonempty geometric ranking abstains;
3. empty both rankings abstains;
4. recommended cost and metadata match the ranking exactly;
5. ranking tampering, nonfinite cost, certificate, evidence, and alias failures are atomic;
6. score/candidate storage permutation leaves the recommendation unchanged;
7. geometric-only fallback is impossible in the ABI;
8. recommendation, hardware approval, and execution authority are separate fields;
9. fixed allocation, deterministic replay, package/C17 surface;
10. timing disclosure and explicit claim boundary.

## Claim boundary

Passing establishes a non-authoritative exact-evidence recommendation receipt. It does not
send commands, approve hardware, prove task success, or authorize execution.

