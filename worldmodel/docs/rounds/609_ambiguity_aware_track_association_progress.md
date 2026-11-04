# Round 609 ambiguity-aware track association: sealed progress

Status: sealed on 2026-08-17  
ABI: v254  
Package version: 2.13.0

ABI v254 constructs a covariance-weighted global one-to-one assignment between
persistent predicted tracks and modality-independent detections. It distinguishes
unique, ambiguous, unmatched, and impossible outcomes. Ambiguity exposes both the
best and runner-up mappings and explicitly withholds fusion authorization.

## Verification

- Strict MSVC warning-as-error build passes; ABI tests pass 3/3.
- Focused ABI v244--v254 reasoning chain passes 31/31.
- Separated identities, a non-greedy global optimum, symmetric crossing ambiguity,
  unmatched counts, hard gates, invalid covariance, and atomic alias refusal pass.
- Track/detection permutation, time translation, common rigid-frame rotation with
  covariance, uncertainty admissibility, and ambiguity strictness pass.
- Unique association flows through ABI v253/v252/v249 and changes ABI v251 schedule
  revalidation from execute-now to wait; ambiguity cannot enter fusion.
- Installed C17 consumer passes; all 253 public headers match source (nine internal).
- Header SHA-256: `22774014DEDCFCEEC4576E995121044B9A2CCFA7FDE1E5727A6E94996AEB90BE`.
- Metadata reports package 2.13.0 and ABI v254.

Score change: perception integration 38% -> 48% (+0.50), persistent environment
state 80% -> 83% (+0.30), multi-object dynamics 60% -> 64% (+0.40), causal search
68% -> 70% (+0.16), end-to-end benchmarks 86% -> 89% (+0.12), and onboarding 84%
-> 86% (+0.04). Overall moves from 73.04% to **74.56%** (public shorthand 75%).
Actual training remains 2%; the formal 60% training milestone remains uncertified.

This is bounded kinematic association, not raw perception, semantic recognition,
learned re-identification, calibrated tracking, multi-scan optimality, intent,
safety, hardware, realtime execution, or execution authorization.
