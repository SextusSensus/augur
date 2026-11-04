# Round 615 joint-scene minimax action selection: sealed progress

Status: sealed on 2026-08-17  
ABI: v260  
Package version: 2.19.0

ABI v260 evaluates a complete candidate-by-scene matrix and proposes only a unique
action candidate minimizing the worst sealed physical cost over every retained ABI
v259 world. It reconstructs ABI v259 and reruns ABI v250 for every matrix cell rather
than trusting caller summaries. A replan in any scene makes that candidate
non-robust; ties and unsafe-all sets abstain. The result is analysis-only.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 356/356.
- Focused ABI v249--v260 moving-world reasoning chain passes 36/36.
- Three action candidates are each evaluated against all 32 simultaneous scenes:
  96 independently recomputed matrix cells with no missing or duplicate receipt.
- A known robust candidate is uniquely selected by exact finite minimax; an exact
  three-way tie abstains, and an unsafe-all fixture returns no robust candidate.
- Every robust row resolves to one consistent lower-level physical path identity.
- Candidate permutation produces a byte-identical canonical certificate.
- Coast-only two-scene worst-case cost is no greater than the complete 32-scene
  cost; increased uncertainty raises the worst-case cost again and never authorizes
  execution.
- Missing cells, duplicate identities, certificate tampering, scene-obstacle
  mismatch, and output aliases fail atomically.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 259 installed public headers match source; nine source headers remain internal.
- ABI v260 header SHA-256:
  `F7222960306CCCB47D008BC6FC2CDD304651ADD9642B4C090B15BF296D747B95`.
- Metadata reports package 2.19.0 and joint-scene minimax ABI v260.

Score change: scientific direction 89% -> 90% (+0.05), causal search 85% -> 89%
(+0.32), multi-object dynamics 83% -> 84% (+0.10), end-to-end benchmarks 98% ->
99% (+0.04), and onboarding 91% -> 92% (+0.02). Overall moves from 79.85% to
**80.38%** (public shorthand 80%). The numerical production-candidate band is not
certified: actual training remains 2%, and hardware, operational safety, perception,
and maintained deployment evidence remain open.

This establishes finite robust analysis over represented alternatives—not learned
policy, probability-calibrated risk, action-conditioned response of other bodies,
optimality outside the finite set, utility truth, safety certification, real-time
control, hardware validation, controller authority, or execution.
