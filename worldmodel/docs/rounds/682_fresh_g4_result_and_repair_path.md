# Round 682: Fresh G4 result and repair path

## Decision

G4 is **not complete**, and the core research-to-product progress remains **60%**.

The independently recomputed campaign contains 90 episodes and 713 decisions. All 10 evidence-integrity checks passed, but only 7 of 10 capability gates passed. The epsilon-optimal rate was 0.900421 against the frozen 0.95 requirement. Mean per-task regret exceeded 0.005 for every task, and one PickCube episode selected only one distinct action.

| Task | Decisions | Epsilon-optimal rate | Mean regret | Mean advantage |
|---|---:|---:|---:|---:|
| PickCube-v1 | 240 | 0.912500 | 0.102899 | -0.025583 |
| PushCube-v1 | 233 | 0.879828 | 0.027597 | 0.019940 |
| PegInsertionSide-v1 | 240 | 0.908333 | 0.131756 | 0.088816 |
| Pooled | 713 | 0.900421 | 0.088005 | 0.027801 |

This is a scientifically useful rejection. The action interface, causal replay, fixed decision horizon, pre-outcome freeze, permutation invariance, finite outputs, and live/counterfactual equality all worked. The failure is decision generalization, not experimental plumbing.

## Diagnosis

Round 680 collected training trajectories with a fixed cyclic exploration index. Fresh G4 instead visited states produced by the learned head's own earlier decisions. This creates a closed-loop state-distribution shift: a ranking error changes the next state, which changes every later decision context.

The failure is not confined to one task. Regret also has a heavy tail: median regret is zero, but the maximum is 13.3875. Macro step 3 has the worst mean regret, 0.228721. Ensemble uncertainty is not a reliable repair trigger in this evidence: its Pearson correlation with regret is only 0.052 for selected-action uncertainty and 0.135 for maximum candidate uncertainty. Therefore we will not tune an uncertainty penalty on the rejected seeds.

## Contamination boundary

Seeds 682000–682029, 692000–692029, and 702000–702029 are permanently analysis-only. They cannot enter training, calibration, checkpoint selection, hyperparameter selection, or a future acceptance claim. The failed 681000 attempt is excluded as well.

## Repair path

Round 683 will collect development-only trajectories under the frozen Round 680 scorer. At each state, the choice is frozen before any outcome is opened; all eight candidates are then labeled by causal replay, and the selected branch becomes the next live state. This is on-policy counterfactual data aggregation and directly targets the observed closed-loop distribution mismatch.

The shared architecture remains intact. No task-specific head, visual input, hardware deployment, video generation, or 3D world generation is introduced. A repaired head must first pass a disjoint development test. Only then may it be opened once on the already frozen Round 684 fresh seed ranges under the unchanged G4 thresholds.

## Round 683 collection result

The preregistered development collection is complete. It contains 96 whole episodes, 768 on-policy states, and 6,144 labeled candidate outcomes. Candidate resets, live restores, and selected live branches all reproduce exactly with maximum error 0.0. The independent dataset verifier passed 20/20 checks.

The aggregated feature corpus contains the 288 original Round 680 training states plus all 768 Round 683 states. Only the 864 training-role states were used to fit normalization; calibration and development-test roles remain unopened by training. The resulting 1,056 × 8 × 477 tensor passed all 14 independent checks. The first verification attempt correctly rejected float32 normalization-statistic serialization; the artifact was regenerated with auditable float64 statistics before passing.

Authoritative machine-readable evidence:

- `build-round682-fresh-g4/fresh-g4-campaign.json`
- `build-round682-fresh-g4/fresh-g4-verification.json`
- `build-round682-fresh-g4/fresh-g4-failure-analysis.json`
- `specs/round683_on_policy_repair_preregistration.json`
