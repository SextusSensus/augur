# Round 14 Frozen Broad Evaluation And Completion Audit

Date: 2026-08-09

## Decision

Round result: **5/5 PASS**  
Accepted boundary: **multi-seed structured prediction and all held-out
embodiment/task trials across reference and PyBullet environments**  
Frontier comparable: **no**  
Project completion: **false**

## Frozen Protocol

Run `33f5ef7c796b20fc`, its checkpoint, recipe, normalization, safety envelope,
runtime protocol, and selection decisions remain frozen. No Round 14 data is
used for training or model selection.

Five new generator seeds produce 60 complete test episodes and 710 transitions.
The conditioned model's aggregate episode RMSE is 0.003549 m versus 0.009518 m
for the source-selected unconditioned ablation, a ratio of 0.3728. Every seed
individually stays below 0.420. Mean episode RMSE is 0.001888 m with a
deterministic 2,000-resample 95% bootstrap interval of [0.001152, 0.002704] m.

The fixed 0.001507 m source-validation interval covers 79.72% of fresh-seed
steps. This passes the predeclared 70% gate but is below its nominal 90%
calibration level. Distribution transfer therefore preserves useful risk
coverage but not nominal calibration.

## Closed-Loop Results

| Controller/environment | Success | Wilson 95% interval | Mean steps | Mean final distance | Safety stops/rejections |
| --- | ---: | ---: | ---: | ---: | ---: |
| runtime / reference | 12/12 | [75.75%, 100%] | 17.33 | 0.02223 m | 0 |
| runtime / PyBullet | 12/12 | [75.75%, 100%] | 35.08 | 0.03046 m | 0 |
| reactive / PyBullet | 6/12 | [25.38%, 74.62%] | 23.17 | 0.42238 m | 6 |

The runtime succeeds on every reach and push for all three embodiments. Its
PyBullet success advantage over reactive control is 50 percentage points.
PyBullet roughly doubles mean execution steps, so virtual transfer is not
cost-free.

## Ablations And Safety

On the six PyBullet push episodes, declaring `sphere-contact` gives 6/6
success. Replacing it with the `point-contact` ablation gives 0/6. The
environment descriptor is therefore causally necessary for the engineered
contact-pose strategy; the frozen dynamics weights alone do not solve this
geometry shift.

Three latency overruns and four workspace-corner adversaries produce seven
safe stops and zero executed unsafe commands.

## Frontier Reference Refresh

The 2026 reference bar strengthens, rather than weakens, our non-comparison:

- [NVIDIA Cosmos 3](https://developer.nvidia.com/blog/develop-physical-ai-reasoning-world-and-action-models-with-nvidia-cosmos-3)
  unifies a multimodal reasoner and diffusion generator; importantly, NVIDIA
  states that the reasoner can be called independently. This supports our
  modular reasoning-core boundary, but Cosmos 3 operates at 16B/64B parameters
  with visual, video, text, audio, and action modalities.
- [Gemini Robotics-ER 1.6](https://deepmind.google/blog/gemini-robotics-er-1-6/)
  is a reasoning-first multimodal model for spatial, multi-view, and embodied
  reasoning. Our system has no learned perception, language grounding, or
  comparable benchmark results.
- [V-JEPA 2](https://ai.meta.com/blog/v-jepa-2-world-model-benchmarks/)
  demonstrates that a non-pixel-generating latent predictor can support
  action-conditioned planning and zero-shot robot control. It uses a 1.2B
  video model, more than one million hours of video, robot interaction data,
  and real Franka deployment; our 50-parameter structured model is not a
  matched alternative.
- [Genie 3](https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/)
  generates interactive 720p environments in real time. That is relevant to
  virtual experiences but remains an optional environment generator, not a
  requirement for our structured reasoning core.

No shared benchmark, modality, training scale, robot, or evaluation protocol
currently permits a numerical frontier comparison.

## Completion Audit

The strongest honest claim is: **a measured, baseline-beating, structured
world-action prototype with multi-seed synthetic evidence and third-party
virtual physics integration**.

Seven critical gaps remain:

1. learned observation-to-belief inference;
2. real robot or hardware-in-the-loop evidence;
3. force, collision, and human-proximity safety;
4. external dataset conversion and an independent no-code user pilot;
5. broad learned collaboration;
6. external AI-system integration;
7. matched frontier benchmark comparison.

Passing Round 14 validates the broader audit; it does not erase these gaps.

## Artifacts

- `configs/round14_broad_evaluation.json`: frozen evaluation gates.
- `experiments/14_broad_evaluation_harness.py`: five-case broad Gauntlet.
- `data/round-14-broad-evaluation.json`: complete per-trial evidence.

