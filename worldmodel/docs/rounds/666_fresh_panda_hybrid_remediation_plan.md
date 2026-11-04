# Round 666 — Fresh Panda Hybrid Training Remediation

Status: **sealed at Gate 8; valid negative learned-validation result**

Entry score: **96.59%**. Round 665 remains an invalid training campaign: three real
optimizer updates occurred, its calibration role was opened, and no learned claim is
allowed. The corrected trainer may be used only in a new campaign with a new evidence
identity and no reuse of contaminated calibration targets.

## Evidence-preserving reset

- Retain the original 192 training episodes; training data are not protected test data.
- Exclude all 48 contaminated calibration episodes from the new campaign.
- Promote the 48 still-unopened Round 665 held-out episodes to fresh calibration.
- Retain the 32 still-unopened input-extreme stress episodes as stress.
- Collect 48 new deterministic episodes from seeds 666000–666047 as the sole held-out
  role, using the already qualified simulator and collection controller.
- Freeze the corrected trainer hash, roles, architecture, steps, baselines, metrics,
  and acceptance rules before opening any new calibration or held-out target.

The corrected campaign must execute exactly 1,000 verified optimizer updates for each
of the hybrid, learned-only, and state-only models. A runtime counter and deterministic
replay must prove the step count; loop iteration count alone is insufficient.

No pixels, video, real hardware, safety authority, deployment, or actuation claim is
introduced by this remediation.

## Completed evidence chain

1. Gate 1 created a fresh campaign after the invalid Round 665 optimizer run.
2. Gate 2 collected 48 new deterministic held-out Panda push episodes.
3. Gate 3 committed disjoint train, calibration, held-out, and stress roles; all
   protected targets were still closed.
4. Gate 4 froze the corrected executable protocol and required runtime optimizer-step
   accounting before training.
5. Gate 5 completed and byte-identically replayed three models with exactly 1,000
   optimizer updates each (3,000 total). Calibration used 48 previously unopened
   episodes and achieved 0.9375 empirical episode coverage. Held-out and stress were
   still closed at this point.
6. Gate 6 froze the one-time blind evaluation, seven model/baseline comparisons,
   horizons 1/5/10, action permutation, uncertainty metric, and all nine conjunctive
   acceptance criteria.
7. Gate 7 opened held-out and stress once and preserved the result without retry.

## Scientific result

The hybrid passed eight of nine preregistered criteria. On the 48-episode held-out
role its normalized RMSE was 0.232946, 0.263993, and 0.276092 at horizons 1, 5, and
10, compared with analytic-prior errors of 0.610532, 0.726698, and 0.799164. Its
one-step contact balanced accuracy was 0.974339, action permutation increased error
substantially, held-out uncertainty coverage was 1.0, and the hybrid also beat the
analytic prior on the stress role.

The sole failed criterion was the frozen one-step comparison with learned-only. The
hybrid/learned-only RMSE ratio was 1.004382, whereas acceptance required a ratio no
greater than 0.99. Because every criterion was mandatory, the correct verdict is
`negative_result_no_learned_claim`. This campaign cannot be tuned or retried now that
its held-out and stress targets are open. A later experiment must use a new campaign,
new protected targets, and a new preregistration.

This negative verdict does not erase the validated training pipeline or the strong
simulation measurements. It means the present hybrid checkpoint is an experimental
artifact, not an approved learned physical-reasoning model, decision authority,
hardware controller, safety component, or deployable product.
