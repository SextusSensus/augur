# Round 486 preregistration: evidence-bound minimax scenario-regime coverage

## Objective

Connect the abstract scenario columns used by ABI v149 minimax to the physical-regime
identities recovered from persistent evidence in ABI v146. Audit whether every
recovered regime is represented by at least one declared minimax scenario before the
finite minimax witness may be described as evidence-regime-covered.

This round audits a finite correspondence relation. It does not infer new scenarios,
validate scenario dynamics, or claim that the recovered regimes exhaust reality.

Implementation note recorded before coding: because ABI v149 preserves content
identities rather than embedding the complete ABI v148 action and loss matrix, the
audit must also receive those two original artifacts and verify their hashes against
the witness. This is necessary to check scenario membership and physical lineage
directly rather than assuming either one.

## Preregistered gates

1. independently validate and content-bind the ABI v149 minimax certificate and
   summary and the ABI v146 physical-context certificate and summary;
2. content-bind an ordered scenario-to-regime correspondence containing exactly the
   scenario IDs used by the minimax matrix identity and nonzero physical-regime key
   identities;
3. require embodiment, action-space, clock-domain, calibration, and final evaluation
   partition lineage to agree with the evidence context inherited by the action;
4. require every mapped regime identity to occur in the reconstructed context and
   reject unknown, duplicate-scenario, unordered, hidden, reserved, or crossed data;
5. compute exact multiplicity for every recovered evidence regime and preserve the
   scenario-to-regime relation in the certificate;
6. mark finite evidence-regime coverage only when every recovered regime has at least
   one scenario and every minimax scenario has one known regime;
7. return a distinct accepted abstention for an incomplete mapping, an uncovered
   recovered regime, an upstream minimax abstention, or unavailable context;
8. preserve the minimax winner, worst loss and scenario, current action lineage,
   reconstructed regime identities, and all input content identities;
9. reject altered paired summaries, duplicate regime rows in reconstructed context,
   dimension mismatches, aliases, and noncanonical capacity atomically;
10. expose deterministic C17 ABI v150 while denying physical-regime completeness,
    scenario-dynamics fidelity, loss-model truth, causal identification, safety,
    controller authority, hardware approval, and execution authority.

## Claim boundary

Passing will prove only that the supplied finite minimax scenarios cover every
physical-regime identity recovered in the supplied persistent-evidence context. It
will not prove that those regimes cover the real environment, that a scenario is a
faithful rollout of its mapped regime, that its loss is correct, or that the action is
safe to execute.
