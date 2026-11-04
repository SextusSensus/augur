# Round 485 preregistration: exact finite-scenario minimax action witness

## Objective

Apply the explicit minimax rule to a current, persistence-qualified action proposal:

\[
a^* = \arg\min_{a \in \mathcal A}\;\max_{w \in \mathcal W} C(a,w).
\]

Use an exact finite candidate-by-scenario loss matrix so the selected action's
worst-case comparison is reproducible without floating-point ordering ambiguity.

## Preregistered gates

1. independently validate and content-bind the current ABI v148 action proposal and
   its paired summary;
2. content-bind a finite loss matrix with unique ordered candidate IDs, unique ordered
   scenario IDs, canonical per-cell rational values, and an explicit cost-semantics ID;
3. require the current proposal's candidate ID to occur exactly once in the matrix;
4. require every active candidate-scenario cell to contain a canonical signed
   numerator and positive denominator, and require hidden capacity to remain zero;
5. compute each candidate's worst-case loss and corresponding worst-case scenario
   exactly using integer comparisons;
6. compute the minimum of those worst-case losses and identify every minimax tie;
7. witness the current proposal only when it is the unique minimax candidate; return
   distinct accepted abstentions when another candidate wins or the minimax solution
   is nonunique;
8. preserve all candidate worst-case values, witness scenarios, the complete loss
   matrix identity, current action fields, and upstream evidence identities;
9. reject duplicate candidates or scenarios, overflow-prone or malformed dimensions,
   altered action summaries, crossed candidate identities, hidden cells, reserved
   fields, and aliases atomically;
10. expose deterministic C17 ABI v149 while denying scenario completeness, loss-model
    truth, adversary realizability, global or continuous-action optimality, safety,
    controller authority, hardware approval, and execution authority.

## Claim boundary

Passing will prove only exact minimax optimality inside the supplied finite candidate
set, supplied finite scenario set, and declared loss semantics. It will not prove that
the scenario set covers the physical world or that the witnessed action is safe.
