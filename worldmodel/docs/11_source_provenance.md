# Source Provenance

This document records source links used to set the current reference bar. It
should be refreshed before major implementation or evaluation phases.

Current review date: 2026-08-10

## V-JEPA 2

Source:

- Meta AI: https://ai.meta.com/research/vjepa/

Why it matters:

- frames world modeling as understand, predict, and plan,
- emphasizes physical reality and outcome anticipation,
- connects world understanding to robot planning.

Project use:

- informs observation-to-state understanding,
- action-conditioned prediction,
- future rollout,
- planning over alternatives.

## NVIDIA Cosmos 3

Sources:

- NVIDIA Technical Blog: https://developer.nvidia.com/blog/develop-physical-ai-reasoning-world-and-action-models-with-nvidia-cosmos-3/
- NVIDIA Newsroom: https://nvidianews.nvidia.com/news/nvidia-launches-cosmos-3-the-open-frontier-foundation-model-for-physical-ai
- NVIDIA Cosmos product page: https://www.nvidia.com/en-us/ai/cosmos/
- NVIDIA Cosmos 3 paper: https://arxiv.org/abs/2606.02800

Why it matters:

- frames physical AI around reasoning, world modeling, and action generation,
- emphasizes multimodal world/action modeling,
- connects understanding, simulation, generation, and action.

Project use:

- informs physical/virtual adapter requirements,
- measurable optimization and performance goals,
- action generation/evaluation expectations,
- multimodal and world-action roadmap pressure.

Adoption boundary:

- Adopt the separation and interaction between physical reasoning,
  action-conditioned prediction, planning, and action generation.
- Study the mixture-of-experts or specialist-pathway idea only if experiments
  show it benefits our state-and-action formulation.
- Do not adopt image generation, video generation, ambient-audio generation,
  photorealistic world simulation, or neural rendering as core requirements.
- Do not claim Cosmos-level multimodal capability from reasoning-only evidence.
- The official architecture states that its reasoner can run independently
  from its generator. This supports our modular boundary; it does not transfer
  Cosmos performance to this project.

## NVIDIA Cosmos Reason 2

Official sources:

- NVIDIA developer announcement: https://forums.developer.nvidia.com/t/nvidia-cosmos-announcements-at-ces-2026/356629
- NVIDIA Cosmos platform: https://www.nvidia.com/en-us/ai/cosmos/

Why it matters:

- emphasizes physical and spatiotemporal reasoning,
- connects reasoning to object localization, trajectories, and robot action
  models,
- offers smaller model sizes relevant to edge and robotics deployment.

Project use and boundary:

- Study its reasoning tasks, trajectory-oriented outputs, long-context state,
  and deployment tradeoffs.
- Translate those lessons into structured state, temporal memory, causal
  prediction, and action selection rather than video-language reasoning.
- Object detection, visual localization, and video input are outside our
  initial core and may only appear later as separately evaluated adapters.

## GAIA

Sources:

- arXiv paper: https://arxiv.org/abs/2311.12983
- Meta research page: https://ai.meta.com/research/publications/gaia-a-benchmark-for-general-ai-assistants/
- Inspect Evals implementation: https://ukgovernmentbeis.github.io/inspect_evals/evals/assistants/gaia/

Why it matters:

- tests robust real-world reasoning,
- includes multimodal and tool-use requirements,
- uses questions that are simple for humans but difficult for advanced AI
  systems.

Project use:

- informs adversarially simple harnesses,
- uncertainty and missing-information reporting,
- tool/adapter evaluation,
- robust multi-step reasoning expectations.

## Meta V-JEPA 2

Official sources:

- Meta model page: https://ai.meta.com/research/vjepa/
- Meta research paper page: https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/

Why it matters:

- demonstrates prediction in a learned representation rather than requiring
  pixel-level future generation,
- connects self-supervised predictive learning with an action-conditioned model
  and robot planning,
- separates broad pretraining from smaller-scale robot interaction data.

Project use and boundary:

- Adopt the principle of predicting compact, decision-relevant representations,
  then post-training action-conditioned dynamics for planning.
- Study goal-conditioned latent planning and data-efficient adaptation.
- Do not make video pretraining, image goals, or visual encoders requirements;
  our first experiments must test the same reasoning principles using explicit
  physical state and actions.

## Google DeepMind Gemini Robotics-ER 1.6

Official sources:

- Google DeepMind announcement: https://deepmind.google/blog/gemini-robotics-er-1-6/
- Google DeepMind model card: https://deepmind.google/models/model-cards/gemini-robotics-er-1-6/
- Google DeepMind robotics overview: https://deepmind.google/models/gemini-robotics/

Why it matters:

- treats embodied reasoning as a high-level capability distinct from the
  low-level vision-language-action controller,
- emphasizes spatial and physical reasoning, task planning, success detection,
  tool or policy invocation, and physical safety constraints,
- documents intended uses and limitations through a model card.

Project use and boundary:

- Adopt hierarchical separation between high-level reasoning and
  embodiment-specific control, explicit success detection, constraint-aware
  planning, and tool/policy interfaces.
- Adopt model-card-style documentation for limitations and safety evaluation.
- Do not adopt its image, audio, or video processing as a core requirement and
  do not infer its visual capabilities from our structured-state model.

## OMEGA-0

Primary sources:

- Project page: https://gentlefress.github.io/OMEGA-0_page/
- arXiv record: https://arxiv.org/abs/2608.06375
- Paper PDF: https://gentlefress.github.io/OMEGA-0_page/assets/2608.06375v1.pdf

Source status:

- arXiv v1 was submitted on 2026-08-06,
- the project page currently marks both code and dataset releases as
  work-in-progress,
- reported results should therefore be treated as paper claims until code,
  data, and independent reproductions are available.

Why it matters:

- defines a latent predictive world-action model for concurrent humanoid
  locomotion and manipulation,
- predicts compact future observation embeddings rather than reconstructing
  future videos,
- maps language, observations, and proprioception to controller-compatible
  whole-body action latents,
- grounds public motion through controller-based simulation replay and deploys
  action chunks in a receding-horizon loop,
- reports one policy across 11 real-world household evaluation tasks.

Project use and boundary:

- Adopt as a reference for coupling predictive latent state with executable
  actions, whole-body action abstraction, controller adaptation, and recursive
  deployment.
- Use its failure-sensitive distinction between one-step prediction and
  continuous action execution to inform our recursive-rollout Gauntlets.
- Study synchronized robot state, whole-body motion, and action-latent data as
  a future schema and onboarding reference when the dataset is released.
- Do not adopt Qwen3-VL, V-JEPA visual features, RGB/depth inputs, video
  queries, or visual foresight as mandatory core components. Those belong in
  optional perception adapters above the structured physical state contract.
- Do not claim OMEGA-0-level humanoid or real-world performance without matched
  embodiments, tasks, data scale, baselines, and hardware experiments.

## Round 14 Source Refresh - 2026-08-09

- NVIDIA Cosmos 3 technical overview:
  https://developer.nvidia.com/blog/develop-physical-ai-reasoning-world-and-action-models-with-nvidia-cosmos-3
- NVIDIA Cosmos 3 technical report:
  https://research.nvidia.com/labs/cosmos-lab/cosmos3/technical-report.pdf
- Google DeepMind Gemini Robotics-ER 1.6 announcement:
  https://deepmind.google/blog/gemini-robotics-er-1-6/
- Google DeepMind Gemini Robotics-ER 1.6 model card:
  https://deepmind.google/models/model-cards/gemini-robotics-er-1-6/
- Meta V-JEPA 2 overview and benchmarks:
  https://ai.meta.com/blog/v-jepa-2-world-model-benchmarks/
- Meta V-JEPA 2 research paper page:
  https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/
- Google DeepMind Genie 3:
  https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/

These sources are used for architectural and capability comparison only. No
numeric comparison is claimed because the project shares none of their input
modalities, datasets, training scale, public benchmarks, or robot protocols.

## Refresh Rule

Before any frontier-style evaluation claim, refresh this file and verify:

- sources are still current,
- newer frontier references have not shifted the bar,
- benchmark claims are not stale,
- project requirements still map to the best available evidence.
