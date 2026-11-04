# Round 590 force-aware attachment gate: sealed progress

Status: sealed on 2026-08-17

The close-to-attachment boundary now consumes fresh, identity-aligned observation,
action, and contact evidence. A close action proposes attachment only when the object
is within grasp distance, the Round 589 polyhedral grasp is force closing, every
declared external wrench is resisted, and each evidence force cap is no greater than
the action's commanded per-contact limit. The proposal is advisory and never writes
predicted attachment into memory.

A later, strictly newer observation reconciles the proposal. An observed attachment
with matching action, actor, object, and relation lineage is accepted; a missed close
retains source support and requests retry; an attachment following an inadmissible
proposal is quarantined. No branch grants execution, hardware, collision-free, or
dynamic-stability authority.

The nominal certificate is `ad985a3870a54ad3`, proposal
`cdbfdcc69f53ce02`, and accepted reconciliation `add11df46318cc3e`.
Replay and rigid rotation are invariant. Low friction, insufficient force, excessive
distance, and forged attachment fail safely. Nine malformed, stale, mismatched, or
tampered controls fail closed.

Score change: multi-object/contact dynamics 35% -> 39% (+0.40 weighted),
goal-conditioned planning 73% -> 76% (+0.24), persistent environment state
55% -> 56% (+0.10), and verification 90% -> 91% (+0.07). Overall moves from
57.92% to **58.73%** (public shorthand 59%). Actual training remains 2%.

This round proves a force-aware proposal and observation-reconciliation boundary.
It does not prove tactile state estimation, dynamic grasp stability, collision-free
motion, real-time control, hardware operation, or learned generalization.
