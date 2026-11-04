# Round 610 ambiguous-identity causal branch decision: sealed progress

Status: sealed on 2026-08-17  
ABI: v255  
Package version: 2.14.0

ABI v255 carries the best and runner-up ABI v254 identity assignments into explicit,
independently recomputed ABI v251 physical-future branches. It emits an action
proposal only when every represented branch agrees on a non-replan decision;
otherwise it returns conservative replan without selecting identity truth.

## Verification

- Strict MSVC warning-as-error full build passes; ABI tests pass 3/3.
- Focused ABI v244--v255 reasoning chain passes 34/34.
- Equal safe futures produce execute-now; safe/crossing disagreement produces
  replan; a unique association reduces exactly to the direct ABI v251 certificate.
- Detection, track, entity, mapping index, association certificate, alternative
  presence, and pointer-alias failures are rejected atomically.
- Branch order, common time translation, common rigid-frame rotation, deterministic
  replay, and uncertainty monotonicity pass.
- Certificate identities use pointer-free semantic request material.
- Installed C17 consumer calls the exported symbol successfully; all 254 public
  headers match source (nine internal).
- ABI v255 header SHA-256:
  `2A347208B3757D54AC1B4DBD239DC0B84ADF062B6C7C00AD1FB242F5A7CF7E75`.
- Metadata reports package 2.14.0 and ABI v255.

Score change: causal search 70% -> 74% (+0.32), persistent environment 83% -> 85%
(+0.20), multi-object dynamics 64% -> 67% (+0.30), planning 98% -> 99% (+0.08),
end-to-end benchmarks 89% -> 92% (+0.12), and onboarding 86% -> 87% (+0.02).
Overall moves from 74.56% to **75.60%** (public shorthand 76%). Actual training
remains 2%; the formal training and hardware-validated milestones remain uncertified.

This is bounded two-hypothesis causal robustness, not raw perception, identity truth,
multi-scan inference, calibrated human behavior, learned rollout, safety certification,
hardware validation, runtime control, or execution authorization.
