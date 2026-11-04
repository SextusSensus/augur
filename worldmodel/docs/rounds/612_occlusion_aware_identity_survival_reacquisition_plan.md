# Round 612 plan: occlusion-aware identity survival and reacquisition

Status: sealed on 2026-08-17; preregistered before implementation  
Target ABI: v257

## Objective

Extend ABI v256 identity histories through bounded missed-observation intervals using
explicit predicted-only states and growing uncertainty, then reacquire structured
detections without confusing prediction with observation or silently asserting
identity truth.

## Gates

1. A bounded missed scan preserves each admissible history as predicted-only with
   increasing age and uncertainty; no observation receipt is fabricated.
2. Reappearance extends each compatible parent through recomputed ABI v254 evidence;
   incompatible histories are pruned only by declared gates.
3. Maximum dropout age retires a history explicitly and cannot be bypassed by stale
   or replayed evidence.
4. History/detection order, common time translation, rigid-frame transforms, and
   increased dropout uncertainty preserve or weaken claims.
5. Epoch gaps, clock regression, false observation flags, lineage forks, stale
   reacquisition, overflow, tampering, and aliases fail atomically.
6. Reacquired terminal alternatives compose with ABI v255 physical-future decisions;
   strict build, installed C17 use, metadata, parity, and predecessor tests pass.

No raw perception, learned appearance model, identity truth, calibrated occlusion
probability, safety, hardware, runtime, controller, or execution authority is claimed.

## Preregistered composition and mathematics

ABI v257 will not define an independent motion or dropout estimator. For identity
hypothesis (h), track (i), and reasoning time (t_k), a missed-observation update
must be a nested ABI v253 recomputation with zero fresh observations:

\[
  (\hat x^{h,i}_{k}, P^{h,i}_{k}, q^{h,i}_{k})
  = F_{253}(x^{h,i}_{k-1}, P^{h,i}_{k-1}, t_k),
\]

where (q\) is exactly one of predicted, stale, or retired under the ABI v253
dropout/retirement thresholds. ABI v257 may join these track results into an identity
history, but may not weaken their state or covariance.

For reacquisition, every non-retired history constructs its own ABI v254 problem:

\[
  A_h = A_{254}(\{\hat x^{h,i}_{k},P^{h,i}_{k}\}_i, D_k).
\]

Unique and ambiguous mappings extend that history; unmatched or impossible results
prune only that parent. Thus evidence is conditioned on history rather than shared
across incompatible histories.

The certificate must distinguish:

- `observed`: supported by current structured detections;
- `predicted_only`: propagated without a current observation;
- `stale`: preserved but beyond the preferred dropout interval;
- `retired`: explicitly no longer eligible for reacquisition or action reasoning.

The following ordering is mandatory:

`ABI v253 track persistence -> ABI v256 identity history -> ABI v257 occlusion/reacquisition -> ABI v255 physical branch decision`.

The request will use fixed capacities of four identity histories and four tracks per
history. If every plausible extension cannot fit, it must refuse atomically rather
than rank by array position.
