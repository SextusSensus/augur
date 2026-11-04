# Model Requirements

This document turns the project ambition into explicit requirements for the
worldmodel. These requirements define what the model must eventually do. They
are not all expected in the first implementation round.

## Identity Requirement

The thing being built is a worldmodel.

It must represent and reason about:

- observations,
- task-relevant state,
- entities and relationships,
- actions and interventions,
- transitions over time,
- constraints,
- uncertainty,
- goals,
- outcomes,
- performance objectives.

The gauntlet is only the build-and-verification method. It must never replace
the model as the project identity.

## Grounding Requirement

The model must be grounded in core mathematics and physics where they apply.

This means physical or measurable tasks should use explicit structure such as:

- quantities,
- units or documented measurement meaning,
- spatial relationships,
- temporal relationships,
- constraints,
- costs,
- risks,
- uncertainty,
- dynamics,
- baselines.

The purpose of this grounding is better optimization and performance. The model
should not merely produce plausible explanations; it should help choose actions
that improve measurable outcomes.

## Modality Boundary Requirement

The scientific core must be able to reason from task-relevant state without
requiring image synthesis, video synthesis, future-frame prediction,
three-dimensional scene generation, or photorealistic rendering.

The project may learn from the reasoning design of multimodal frontier world
models, including their approaches to latent prediction, temporal reasoning,
planning, action generation, uncertainty, and safety. Any perceptual front end
must remain an adapter to the core world-action model and must have its own
evaluation boundary. A visual input pathway may be added for a deployment, but
it must not silently become the definition of physical understanding.

## Self-Service Training Requirement

External users must eventually be able to train supported adapters, fine-tune
models, or execute approved full-training recipes through declarative
configuration and a guided interface without modifying the internal model or
training code.

The platform must provide canonical data and embodiment contracts, converters,
validation, reproducible splits, versioned recipes, baseline evaluation,
uncertainty calibration, model cards, and compatible export packages. It must
support local/private training and must distinguish a completed run from an
evaluated or deployment-approved model.

No-code operation does not remove the user's obligation to provide or verify
units, coordinate frames, action semantics, task success, and hardware safety.
For a supported recipe, the division of labor is explicit: the platform owns
the model mathematics, physics priors, training loop, validation, evaluation,
and packaging; the user supplies or collects data and declares its physical,
task, licensing, and safety meaning. Community datasets and converters may
expand the supported boundary only after reproducible quality and leakage
checks pass.

The supported-user contract is therefore "describe, provide data, validate,
train, evaluate, and export," not "implement the model." Both graphical and
command-line workflows must compile to the same versioned configuration. The
system must refuse unknown physical semantics rather than infer them from
column names, and it may claim complete no-code training only after an
independent user reproduces a run on independently sourced compatible data
without source changes or developer intervention.

## Physical World Requirement

For physical tasks, the model must support reasoning about real-world change.

At minimum, it must eventually handle:

- objects and agents,
- position or spatial relationships,
- motion or state change,
- contact or interaction where relevant,
- safety constraints,
- action effects,
- prediction error,
- partial or noisy observations.

The model does not need to start as a full physics simulator, but it must leave a
clear path toward physically meaningful prediction, planning, and evaluation.

## Virtual Task Requirement

For virtual tasks, the same core model concepts must apply.

The model should support digital environments such as:

- simulations,
- games,
- digital twins,
- planning sandboxes,
- software task environments,
- multi-agent virtual workspaces.

Virtual task support must not become a separate hidden model. It should use the
same observation, state, action, transition, prediction, uncertainty, and outcome
contracts used for physical tasks.

## Collaboration Requirement

The model must support shared task understanding for multiple actors.

Actors may include:

- AI agents,
- robots,
- software tools,
- humans represented in task state,
- mixed physical and virtual actors.

The model must eventually reason about:

- actor capabilities,
- role assignment,
- dependencies,
- conflicts,
- handoffs,
- progress,
- blocked states,
- unsafe states,
- shared uncertainty.

This is especially important when agents and robots need to collaborate on the
same task without each one operating from a separate private guess of reality.

## AI-System Integration Requirement

The model may be connected to other AI systems.

Other systems may use it to:

- ground high-level plans,
- evaluate proposed actions,
- predict consequences,
- compare futures,
- detect risk,
- improve task execution.

This is a supported use case, not the definition of the model.

## Optimization Requirement

The model must support optimization against measurable objectives.

Optimization may involve:

- prediction error,
- task completion time,
- action cost,
- energy or resource use,
- safety margin,
- reliability,
- robustness,
- coordination efficiency,
- recovery from failure.

A claim of better performance must include a baseline or comparison. If there is
no measurable objective, baseline, or evaluation artifact, the optimization
claim is not accepted.

## Reasoning Requirement

The model must eventually support frontier-style reasoning patterns:

- infer state from incomplete observations,
- predict likely futures,
- compare counterfactual futures,
- choose actions under constraints,
- revise plans after new observations,
- distinguish success, failure, blocked, unsafe, and uncertain states,
- explain why a prediction or plan changed.

This reasoning must be grounded in the model's contracts and evidence, not only
in generated language.

## Evidence Requirement

Every serious capability claim must have evidence.

Acceptable evidence can include:

- contract tests,
- harness results,
- benchmark reports,
- scenario traces,
- regression results,
- baseline comparisons,
- failure analyses.

The evidence must directly test the claimed capability. A demo that only looks
impressive does not count if it does not pressure the actual requirement.

## Completion Requirement

The goal is complete only when the model satisfies the full specification with
strong evidence.

Completion requires:

- all requirements in this file are implemented or intentionally superseded by a
  stronger documented requirement,
- every capability in `04_evaluation_matrix.md` has direct passing evidence,
- physical and virtual use cases are both tested,
- collaboration is tested with multiple actors,
- optimization is measured against baselines,
- uncertainty and safety are tested through adversarial cases,
- the docs, implementation, harnesses, and evidence agree.

Until these conditions are met, the project remains active.
