# Round 608 conservative multi-source fusion and persistence: sealed progress

Status: sealed on 2026-08-17  
ABI: v253  
Package version: 2.12.0

ABI v253 aligns multiple already-associated structured observations to a common time,
uses equal-weight covariance intersection without a source-independence assumption,
adds between-source disagreement covariance, and emits the ABI v252/v249 tracked
observation and motion-hypothesis chain. With no fresh source it propagates a prior
track through explicit predicted, stale, and retired states.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v253 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v244--v253 reasoning chain: 28/28 passed.
- Identical duplicate evidence does not reduce covariance; contradictory evidence
  moves the mean and enlarges covariance by measured disagreement.
- Fresh, bounded-dropout, stale, and retired states pass; invalid PSD, identity,
  frame, duplicate-source, trailing-data, and alias cases fail atomically.
- Source permutation, common time translation, common rigid rotation including
  covariance, and disagreement monotonicity pass.
- A fused crossing track changes downstream schedule revalidation to wait.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 252 declared public headers are installed and byte-identical to source; nine
  source-only headers remain intentionally internal.
- ABI v253 header SHA-256:
  `477A2AB6EB73782437CE787032E1BAF83775385B7C49BBA07652189147E0C8E9`.
- Package metadata reports package 2.12.0 and ABI v253.

Score change: perception integration 30% -> 38% (+0.40 weighted), persistent
environment state 76% -> 80% (+0.40), multi-object/contact/agent dynamics 57% -> 60%
(+0.30), end-to-end benchmarks 84% -> 86% (+0.08), and product onboarding 82% -> 84%
(+0.04). Overall moves from 71.82% to **73.04%** (public shorthand 73%). Actual
training remains 2%; the formal 60% training milestone remains uncertified.

Association evidence is required but not proven by this ABI. The result does not
prove raw perception, correct identity association, source independence, calibration,
human intent, learned prediction, safety, hardware, realtime control, or execution.
