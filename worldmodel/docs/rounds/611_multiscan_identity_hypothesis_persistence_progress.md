# Round 611 multi-scan identity-hypothesis persistence: sealed progress

Status: sealed on 2026-08-17  
ABI: v256  
Package version: 2.15.0

ABI v256 persists a bounded identity-hypothesis set across structured observation
epochs. Every parent history supplies its own recomputed ABI v254 association
problem, producing explicit parent/child lineages and cumulative physical-association
costs. Alternatives are removed only when physically infeasible or outside the
declared retention margin; plausible overflow fails closed.

## Verification

- Strict MSVC warning-as-error full build passes; ABI tests pass 3/3.
- Focused ABI v244--v256 reasoning chain passes 37/37.
- A unique first scan yields one history; an ambiguous crossing yields two; a second
  ambiguous epoch expands two parents to four children with exact lineage coverage.
- Later branch-conditioned unique evidence reduces the set from two to one by the
  declared cost margin; a physically impossible parent is pruned independently.
- Previous certificates remain byte-immutable; deterministic replay passes.
- Association-branch order, detection order, common time translation, common rigid-
  frame rotation, and increased-uncertainty non-authority pass.
- Stale sequence, duplicate or missing parents, tampered prior/nested evidence,
  plausible-capacity overflow, and output aliases fail atomically.
- ABI v254 was corrected to report its actual paired-track count for ambiguous
  outcomes; ABI v254--v256 predecessor tests pass after the correction.
- Retained terminal mappings compose with ABI v255 robust physical-future decisions.
- Installed C17 consumer calls the exported symbol; all 255 public headers match
  source (nine internal).
- ABI v256 header SHA-256:
  `DCA131F8790DC4681815F4DB83A7E6CE2745A63800EA7B9029DFA271AC56340D`.
- Metadata reports package 2.15.0 and ABI v256.

Score change: persistent environment 85% -> 90% (+0.50), multi-object dynamics 67%
-> 70% (+0.30), causal search 74% -> 76% (+0.16), perception integration 48% ->
52% (+0.20), end-to-end benchmarks 92% -> 94% (+0.08), and onboarding 87% -> 88%
(+0.02). Overall moves from 75.60% to **76.86%** (public shorthand 77%). Actual
training remains 2%; training and hardware milestones remain uncertified.

This is bounded, cost-conditioned structured tracking—not raw perception, learned
re-identification, unbounded global data association, calibrated identity truth,
occlusion survival, learned behavior, safety, hardware, runtime, or execution.
