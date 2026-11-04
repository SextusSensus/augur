# Round 490 preregistration: transition-grounded minimax proposal join

## Objective

Join ABI v153 exact transition-derived loss reconstruction to ABI v149 finite minimax
witness so that a proposed action is traceably selected from losses derived from the
same physical transition hypotheses, rather than merely sharing an unverified matrix
identifier.

## Preregistered gates

1. independently validate and content-bind the ABI v153 reconstruction, ABI v149
   minimax witness, ABI v151 transition binding, and original loss matrix;
2. require the reconstruction and minimax witness to bind the identical canonical
   matrix content, matrix ID, cost-semantics ID, candidate order, and scenario order;
3. require every active reconstructed numerator and denominator to equal both the
   matrix cell and the values consumed by the minimax witness;
4. independently recompute each candidate's worst scenario and exact reduced rational
   worst loss using overflow-free comparison;
5. independently recompute the finite minimax set and require the witness candidate,
   worst scenario, worst loss, and tie count to match;
6. bind the winning candidate to its action-descriptor identity and complete set of
   transition-hypothesis identities;
7. certify a transition-grounded finite minimax proposal only when model evidence,
   loss reconstruction, and the unique minimax witness are all available;
8. return distinct accepted abstentions for unavailable transition-derived losses,
   unavailable minimax witness, and a nonunique finite minimax set;
9. reject crossed matrices, candidates, scenarios, cost semantics, rational cells,
   altered summaries, hidden fields, reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v154 while denying objective validity, dynamics
    truth, causal identification, scenario completeness, global optimality, safety,
    controller authority, hardware approval, and execution authority.

## Claim boundary

Passing will prove that the finite proposed candidate is the unique minimax choice for
the supplied scenarios and that every compared loss is exactly derived from the bound
transition intervals and declared objective. It will not prove that those scenarios,
models, or preferences are correct or complete, nor authorize physical execution.
