# Round 611 plan: multi-scan identity-hypothesis persistence

Status: sealed on 2026-08-17  
Target ABI: v256

## Objective

Persist a bounded set of identity hypotheses across multiple structured observation
epochs, extend each hypothesis with ABI v254 association evidence, and prune only by
declared physical infeasibility or deterministic bounded cost rules. Preserve
alternative lineage so temporary crossings do not force an unsupported identity.

## Gates

1. Unique observations extend one lineage exactly; ambiguous crossings retain all
   admissible bounded alternatives with explicit parent/child identities.
2. Later disambiguating evidence can collapse alternatives without rewriting prior
   history or claiming identity truth beyond the evidence.
3. Hypothesis order, detection order, common time translation, and common rigid-frame
   transforms preserve the semantic hypothesis set.
4. Increased uncertainty cannot create a stronger identity or action claim.
5. Stale epochs, lineage forks, missing parents, duplicate children, overflow,
   tampered nested evidence, and aliases fail atomically.
6. ABI v255 consumes the retained terminal alternatives; strict build, installed C17
   use, metadata, header parity, and predecessor-chain tests pass.

No raw perception, learned re-identification, globally optimal unbounded tracking,
identity truth, calibrated behavior, safety, hardware, runtime, or execution authority
is claimed.
