# Round 608 plan: conservative multi-source track fusion and persistence

Status: active; preregistered before implementation  
Target ABI: v253

## Question

Can independently produced structured observations of the same physical entity be
combined and persisted without assuming unknown cross-source independence, while
remaining conservative enough for downstream physical decisions?

## Intended contract

- Input: two or more ABI v252-compatible tracked observations, explicit entity/track,
  frame, units, source, time, association-evidence, and environment-epoch lineage.
- Align observations to one declared reasoning time.
- Fuse means and positive-semidefinite covariances with covariance intersection when
  cross-correlation is unknown; never use an independence-only Kalman update silently.
- Maintain one bounded persistent track through fresh updates and declared temporary
  dropout; mark stale/retired states explicitly.
- Emit an ABI v252 observation and downstream ABI v249 hypothesis without granting
  execution authority.

## Preregistered gates

1. Identical observations remain unchanged; contradictory observations enlarge or
   conservatively relocate the result according to the declared fusion rule.
2. Output covariance is symmetric PSD and does not become spuriously overconfident
   under duplicate or correlated-source evidence.
3. Source permutation, common time translation, and common rigid-frame rotation
   preserve semantic results.
4. Fresh updates, bounded dropout, stale retirement, identity conflict, unit/frame
   mismatch, invalid covariance, and atomic alias refusal are tested.
5. The fused output drives the existing moving-obstacle and schedule-revalidation
   chain in at least one decision-changing scenario.
6. Strict build, isolated installed C17 consumption, metadata, public-header parity,
   and focused predecessor regression pass.

## Claim boundary

This round will not prove raw perception, learned association, source independence,
sensor calibration, human intent, globally optimal tracking, safety certification,
hardware readiness, realtime control, or execution authorization.
