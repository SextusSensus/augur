# Round 487 preregistration: candidate-scenario transition-hypothesis binding

## Objective

Replace the implicit meaning of each minimax loss cell with an explicit physical
transition hypothesis. For every candidate-scenario pair, bind the current physical
state, typed candidate action, evidence-backed regime, prediction horizon, dynamics
model lineage, and dimensioned predicted next-state interval used to derive a loss.

This round establishes complete and reproducible physical semantics for the finite
matrix. It does not yet prove that the dynamics prediction or the derived loss is
correct.

Implementation note recorded before coding: ABI v150 preserves the current action's
content identity but not its live-state and typed-channel payload. ABI v151 therefore
also receives the original ABI v148 action and verifies that identity directly so the
state snapshot and current catalog entry can be joined without an implicit assumption.

## Preregistered gates

1. independently validate and content-bind ABI v150 scenario-regime coverage, its
   paired summary, the original ABI v149 matrix, and the current physical-state
   snapshot lineage;
2. require exactly one transition hypothesis for every active candidate-scenario
   matrix cell and none in hidden capacity;
3. bind each hypothesis to the exact candidate ID, scenario ID, mapped regime key,
   initial-state identity, action-space and embodiment IDs, dynamics-model identity,
   and positive canonical rational horizon;
4. require ordered, unique, dimensioned next-state channels with explicit units,
   finite interval bounds, and lower bounds not exceeding upper bounds;
5. require every candidate's typed action identity and every scenario's regime
   identity to remain consistent across all of its cells;
6. preserve a deterministic content identity for each transition hypothesis and the
   complete candidate-by-scenario transition-identity matrix;
7. certify finite transition-semantic completeness only when every minimax cell has
   a valid, lineage-consistent physical hypothesis;
8. return distinct accepted abstentions for incomplete cell coverage, unavailable
   scenario-regime coverage, unavailable current state, or incompatible state/action
   dimensions;
9. reject duplicate cells, crossed candidates or scenarios, mismatched regimes,
   noncanonical horizons, nonfinite or inverted intervals, unit mismatches, hidden
   fields, reserved fields, altered summaries, and aliases atomically;
10. expose deterministic C17 ABI v151 while denying dynamics-model truth, rollout
    calibration, loss correctness, causal identification, real-world regime
    completeness, safety, controller authority, hardware approval, and execution.

## Claim boundary

Passing will prove that every finite minimax loss cell has a complete, dimensioned,
reproducible transition hypothesis tied to the current state, candidate action, and
evidence-backed regime. It will not prove that the predicted transition will occur or
that its loss is physically correct.
