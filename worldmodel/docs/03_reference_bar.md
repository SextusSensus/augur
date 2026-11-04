# Reference Bar

This document records the external bar we are using to shape the worldmodel.
These references are not the product. They help define what strong evidence
should look like.

## Reference Anchors

### V-JEPA 2

Useful bar:

- understand physical reality,
- anticipate outcomes,
- plan efficient strategies,
- learn from observation with minimal supervision,
- connect world understanding to robot planning.

Project translation:

- our model needs observation-to-state understanding,
- action-conditioned prediction,
- future rollout,
- planning over alternatives,
- physical grounding instead of only symbolic labels.

### Gemini Robotics-ER 1.6

Useful bar:

- embodied reasoning,
- spatial and physical reasoning,
- task planning and success detection,
- high-level invocation of tools and robot policies,
- documented safety evaluation and limitations.

Project translation:

- our reasoning core should remain separate from embodiment-specific control,
- task state needs explicit success, failure, blocked, and retry tracking,
- policies/tools should be invoked through typed interfaces,
- safety behavior and limitations need separate measured evidence.

### NVIDIA Cosmos 3

Useful bar:

- physical AI reasoning,
- world modeling,
- action generation,
- multimodal inputs and outputs,
- benchmarked physical AI performance.

Project translation:

- our model should eventually support physical and virtual adapters,
- model state should connect perception, prediction, and action,
- optimization and performance should be measurable,
- reasoning should include motion, causality, physics, and action.

### OMEGA-0

Useful bar:

- one model for concurrent whole-body locomotion and manipulation,
- controller-compatible action latents rather than only descriptive outputs,
- compact future observation embeddings rather than future-pixel reconstruction,
- proprioceptive state combined with action-aware predictive learning,
- receding-horizon execution of smooth action chunks on real hardware.

Project translation:

- our shared action representation should be explicitly convertible into
  embodiment-specific controller commands,
- recursive prediction and action execution must be evaluated together rather
  than inferred from teacher-forced one-step accuracy,
- future-state representations should remain compact and decision-relevant,
- whole-body coordination and simultaneous motion/manipulation should become a
  benchmark beyond the initial planar manipulation substrate,
- OMEGA-0's RGB/depth encoders, visual-language model, and visual prediction
  path are optional upstream adapters, not requirements of our structured-state
  reasoning core.

### GAIA

Useful bar:

- robust real-world reasoning,
- multi-step tool use,
- multimodal handling,
- tasks that are simple for humans but difficult for advanced AI systems.

Project translation:

- our harnesses should test practical task robustness, not only academic toy
  success,
- the model should expose when it is uncertain, blocked, or missing information,
- evaluation should include adversarially simple cases that reveal brittle
  reasoning.

## What This Means For Our Completion Bar

The worldmodel cannot be considered complete until it has direct evidence for:

- physical state understanding,
- virtual task understanding,
- action-conditioned future prediction,
- counterfactual planning,
- safety and constraint reasoning,
- multi-agent or robot-agent coordination,
- optimization over measurable objectives,
- uncertainty and failure handling,
- transfer through shared contracts,
- frontier-style evaluation against current reference capabilities.

## What Does Not Count

The following do not prove completion:

- a demo that only works for one scripted scenario,
- a harness that does not directly test the claimed capability,
- task-specific code hidden behind general names,
- physical-sounding language without mathematical or physical behavior,
- planning that only emits an action without predicting consequences,
- integration with another AI system presented as the model's identity.

The reference bar should be reviewed again before major implementation phases,
because frontier systems and benchmarks are moving quickly.

## 2026-08-09 Refresh

The reference bar was refreshed for Round 14 using primary sources. NVIDIA
Cosmos 3 now explicitly combines reasoning, world generation, and action
generation, while allowing its reasoner tower to run independently. Gemini
Robotics-ER 1.6 strengthens the bar for reasoning-first spatial and embodied
understanding. V-JEPA 2 remains the strongest direct precedent for a
non-pixel-generating predictive representation used in robot planning. Genie 3
strengthens the separate bar for generated interactive virtual environments.

Our structured system is aligned with the modular reasoning/prediction/planning
principle, but it is not frontier-comparable: it lacks learned multimodal
perception, internet/video-scale pretraining, broad tasks, real robots, and
matched public benchmark results.

## 2026-08-10 OMEGA-0 Addendum

OMEGA-0 strengthens the reference bar for joining predictive representation
learning with controller-ready whole-body action generation. It is especially
relevant because its predictive objective operates on compact future
observation embeddings instead of reconstructing future video. This supports
our decision not to make video generation a world-model requirement.

The comparison remains architectural, not numerical. OMEGA-0 uses language,
RGB/depth observations, visual foundation-model features, diffusion action
generation, controller replay, and a 40+ hour real-world humanoid dataset. Our
current evidence uses structured states and a planar simulated substrate. Its
visual stack therefore remains outside our core, while its latent prediction,
controller-compatible action representation, whole-body coordination, and
receding-horizon deployment provide direct research hypotheses.
