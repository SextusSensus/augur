# Round 83 Plan: Latent-Conditioned Transition Prediction

Date preregistered: 2026-08-09  
Status at preregistration: no Round 83 fit or evaluation executed

## Question

Does the frozen causal calibration fingerprint from Round 82 improve prediction
of later physical transitions across held mechanisms, rather than merely decode
friction in an audit?

## Causal population

Use the immutable Round 81 factorial records. For each context, execute the
frozen Round 82 probe logically by selecting its root transition. Its
fingerprint may condition only later records whose history begins with that
probe action. The probe transition cannot predict itself. Sibling,
counterfactual, unexecuted, context-ID, role, and friction inputs are forbidden.

Source selection uses the five calibration friction values. Validation holds
out every record from one complete friction value at a time, including all six
geometries. The three interpolation friction values remain sealed until the
model family and ridge are frozen.

## Models

Fit paired standardized multi-output ridge models:

- observable baseline: pre-state robot/object position, object velocity,
  commanded action, robot-object displacement, and history depth;
- conditioned candidate: the identical features plus the 16-coordinate frozen
  causal probe fingerprint.

Both predict next object displacement, next object velocity, normal impulse,
and contact score. Position is reconstructed as current position plus predicted
displacement. Contact scores are thresholded at `0.5`. Ridge is selected solely
by the worst then mean source-held normalized aggregate error.

## Metrics and gates

Normalize position/displacement and velocity RMSE by their source target RMS,
impulse RMSE by source impulse RMS, and contact error as one minus balanced
accuracy. Their unweighted mean is the aggregate error.

Acceptance requires:

1. exact Round 75/81/82 lineage and unchanged upstream bytes;
2. exact causal post-probe population with no probe-self or sibling reads;
3. complete whole-friction source folds and no external selection reads;
4. at least 5% mean source aggregate improvement over the paired baseline;
5. at least 2% improvement in the worst source friction fold;
6. at least 5% untouched unseen aggregate improvement;
7. no unseen physical quantity degrades more than 5%;
8. unseen contact balanced accuracy is at least 0.70;
9. shuffling source probe fingerprints across mechanisms worsens aggregate
   error by at least 5%;
10. strict schema/refusal tests, deterministic repeat, independent child-
    process reproduction, and immutable upstream evidence all pass.

No threshold may be changed after reading Round 83 metrics. Failure retains the
Round 75 checkpoint as the only accepted teacher-forced transition authority.

## Claim boundary

Passing establishes simulated causal-latent-conditioned teacher-forced
transition improvement on the factorial benchmark. It does not establish
closed recursive rollout, planning, policy, real-probe safety, hardware, or
deployment authority.
