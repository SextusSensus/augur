# Round 615 plan: joint-scene minimax action selection

Status: active; preregistered before implementation  
Target ABI: v260

## Objective

Compare distinct robot action candidates against every complete ABI v259 joint-scene
future and return a deterministic, fail-closed minimax decision. This connects the
environment model's simultaneous possible futures to an explicit answer to “which
available action is least bad in the worst retained physical case?”

## Preregistered decision rule

For candidates \(a\in A\), scenarios \(s\in\mathcal S\), and a dimensioned,
declared cost \(J(a,s)\), define

\[
W(a)=\max_{s\in\mathcal S}J(a,s),\qquad
A^*=\operatorname*{arg\,min}_{a\in A}W(a).
\]

Every candidate must be evaluated against every retained scenario. A proposal is
unique only when one admissible candidate is separated from all competitors by the
declared tolerance. Ties, incomplete coverage, invalid evidence, or no admissible
candidate abstain. The result remains proposal-only and cannot authorize execution.

## Gates

1. At least three distinct robot action/path candidates are evaluated against all
   32 ABI v259 challenge scenarios with an explicit candidate-by-scenario matrix.
2. Worst-case cost and witness scenario are recomputed from sealed lower-level
   collision/schedule results; caller-supplied summaries are not trusted.
3. The known robust candidate is selected uniquely; a constructed tie abstains and
   an unsafe-all fixture returns no admissible proposal.
4. Candidate order and scenario order do not change the canonical result.
5. Adding a plausible scenario or enlarging uncertainty cannot improve a candidate's
   worst-case claim or turn abstention/replan into unsupported execution.
6. Missing matrix cells, duplicate identities, unit/frame/time mismatch, stale
   lineage, certificate tampering, NaNs, overflow, and aliases fail atomically.
7. Strict build, installed exported-symbol C consumer, metadata, header parity,
   predecessor chain, and full regression suite pass.

## Claim boundary

This round will establish finite robust decision analysis over represented futures.
It will not establish learned policy, optimal control over unrepresented worlds,
calibrated risk probability, utility truth, safety certification, real-time control,
hardware validation, controller authority, or execution.
