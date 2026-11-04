# Round 11 Cross-Embodiment Transfer

Date: 2026-08-08

## Decision

Round result: **8/8 PASS**  
Accepted boundary: **synthetic, descriptor-conditioned transfer across three planar embodiments plus exact equivalence at a process-isolated simulator boundary**  
Project completion: **false**

## Question And Method

Can one dynamics model trained on `source-light` and `source-medium` predict a
held-out `target-heavy` embodiment without receiving its hidden contact
efficiency? The benchmark contains reach and push trajectories for all three
families. The model may use declared deployment descriptors—actuator gain and
payload ratio—but the target's sampled contact efficiency remains execution
ground truth only. Model selection uses source validation data; the 48-step
target test set is frozen.

The residual ridge model is

\[
\hat p_{t+1}=p_t+v_t\Delta t+W^T\phi(s_t,a_t,e)+b,
\]

where `e` contains declared embodiment descriptors. This is a compact
structured dynamics model, not a visual generator.

## Results

| Model | Target-heavy test RMSE |
| --- | ---: |
| shared, no embodiment conditioning | 0.014834 m |
| shared, conditioned, zero shot | **0.005460 m** |
| target-only specialist (oracle reference) | 0.000267 m |

Conditioning reduces zero-shot RMSE by 63.2%. The selected shared model has 50
parameters and uses ridge lambda 0.0001.

Adding 1, 2, 4, 8, and 26 target training episodes gives RMSE 0.003876,
0.003876, 0.004033, 0.003031, and 0.002335 m. Adaptation therefore helps
overall, but is not monotonic: four episodes are slightly worse than two. The
fully adapted shared model remains worse than the target-only specialist. Both
facts are retained as negative evidence, not hidden.

## External Boundary

A standalone standard-library JSON-lines simulator runs in a separate Python
process and imports no `worldmodel` code. Across reach and push for all three
embodiments, five actions per case reproduce benchmark robot/object states with
0.0 m maximum error. An out-of-envelope 9 m/s command is rejected.

This proves protocol separation and reference-law equivalence. It is not a
third-party simulator, hardware-in-the-loop, or sim-to-real result.

## Artifacts And Next Proof

- `src/transfer.py`: benchmark, shared/specialist training, checkpoints, adapter.
- `simulators/planar_external_sim.py`: isolated reference process.
- `configs/round11_transfer.json`: frozen experiment configuration.
- `data/round-11-cross-embodiment-v0_2/`: 108 episodes and 1,289 steps.
- `experiments/11_cross_embodiment_transfer_harness.py`: eight checks.
- `data/round-11-cross-embodiment-transfer.json`: machine evidence.

Round 12 should turn these primitives into the documented self-service,
configuration-driven training workflow: validate user data, train without code
edits, evaluate against fixed gates, package a lineage-checked model, and emit
a deployment report.

