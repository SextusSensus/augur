# Round 586 PyTorch zero-step trainer adapter: plan

Status: preregistered

## Objective

Bind both framework-neutral trainer specifications to real PyTorch modules, losses,
AdamW initialization, and SafeTensors serialization. Prove numerical shapes,
analytic-residual composition, deterministic initialization, finite synthetic loss,
and checkpoint round trip without reading dataset rows or performing backward or
optimizer operations.

## Gates and claim boundary

Learned and hybrid modules must have their specified outputs and distinct parameter
graphs. Two relocated bindings must reproduce byte-identical initialized artifacts.
Spec/family/dimension/status/checkpoint/output/path substitutions fail closed. The
adapter records zero dataset rows, backward calls, optimizer steps, and training
calls; initialized parameters are never described as learned weights.

Passing proves framework binding and initialization only, not training, optimizer
correctness over time, learned performance, evaluation, export, or deployment.
