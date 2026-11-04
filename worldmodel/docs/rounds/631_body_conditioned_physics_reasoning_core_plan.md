# Round 631 Body-Conditioned Physics-Reasoning Core Plan

Status: preregistered before implementation  
Training execution: forbidden in this round  
Physical execution authority: false

## Purpose

Build the trainable core that is still missing between the repository's rigorous
analytic physics stack and its user-operated training infrastructure. The model must
represent variable robot bodies, movable environment entities, joints, contacts,
actions, goals, uncertainty, and causal alternatives in one shared contract. It is a
non-visual reasoning model: perception systems may populate its state, but images,
video, meshes, and world generation are neither required inputs nor outputs.

This round does not train weights. It creates and verifies the mathematical model,
tensor contract, executable PyTorch implementation, rollout interface, and no-code
training binding so a later authorized user can train it on compatible data.

## Mathematical object

At time (t), the structured state is

\[
S_t=(V_t,E_t,J_t,C_t,G_t,M_t),
\]

where (V_t) contains typed body/entity states, (E_t) contains persistent spatial
and semantic relations, (J_t) contains articulated-joint states and limits,
(C_t) contains contact hypotheses and measured contact quantities, (G_t) contains
the goal, and (M_t) contains validity masks and lineage. The typed action (A_t)
contains body-relative commands such as joint effort/velocity, base twist, and
gripper commands, with capability masks preventing undefined channels.

The core computes an analytic proposal (F_{\mathrm{phys}}(S_t,A_t,\Delta t)), a
learned bounded correction, uncertainty, discrete interaction events, and a safety-
neutral action score:

\[
\begin{aligned}
h_t &= \operatorname{GraphCore}_{\theta}(S_t,A_t,G_t),\\
\Delta S_t &= F_{\mathrm{phys}}(S_t,A_t,\Delta t)
             + B(S_t)\tanh R_{\theta}(h_t),\\
p(z_{t+1}\mid S_t,A_t) &= \operatorname{softmax} Z_{\theta}(h_t),\\
U_{t+1} &= \operatorname{softplus} U_{\theta}(h_t),\\
q_t &= Q_{\theta}(h_t,G_t).
\end{aligned}
\]

The model predicts distributions and candidate consequences, not actuator authority.
All executable commands still require the independent typed safety gateway.

## Frozen gates

1. **Canonical variable-body contract:** finite, unit-declared, mask-complete body,
   relation, joint, contact, goal, and action tensors support different embodiments
   without changing model code.
2. **Identity and lineage:** every tensor batch binds embodiment, state receipt,
   session, epoch, timestamp, frame, units, and capability manifest; cross-identity
   composition fails closed.
3. **Mask and permutation semantics:** padding is observationally inert; entity,
   relation, joint, and contact permutations preserve corresponding outputs exactly
   within a preregistered numerical tolerance.
4. **Physics-conditioned transition:** the analytic proposal is an explicit input;
   learned corrections are dimensioned and bounded, quaternions are normalized, and
   invalid mass, inertia, timestep, or nonfinite values are refused atomically.
5. **Causal event and uncertainty heads:** next-state distribution, contact-mode
   logits, constraint-violation logits, aleatoric scale, and epistemic member identity
   are separate, finite outputs with no silent confidence promotion.
6. **Counterfactual rollout:** one immutable state can be evaluated against at least
   eight actions for at least eight recurrent steps while preserving branch lineage,
   stochastic identity, and action-conditioned divergence.
7. **Embodied action scoring:** goal-conditioned feasibility and value heads consume
   predicted physical consequences; masked/unsupported channels abstain, and no head
   emits torques, velocities, or gripper commands outside the typed proposal contract.
8. **Reduction and scientific tests:** zero learned correction reduces exactly to the
   analytic proposal; free motion, articulated action, support/contact, object push,
   masking, permutation, frame transformation, and counterfactual interventions pass.
9. **No-code training binding:** existing job configuration selects this model family,
   constructs it in real PyTorch, round-trips SafeTensors, probes forward/backward
   shapes without consuming user rows or taking optimizer steps, and requires no code
   edits from the training user.
10. **Packaging and regression:** source and installed execution agree; tampered model,
    tensor, identity, or package inputs fail closed; strict build/lint, focused tests,
    predecessor seals, and the complete registered suite pass.

## Required artifacts

- A versioned JSON model/tensor specification with exact maxima, dimensions, units,
  masks, invariants, equations, output semantics, and authority boundary.
- Canonical Python tensorization and validation code independent of PyTorch.
- A real PyTorch graph model with deterministic initialization and SafeTensors-only
  checkpoint serialization.
- Analytic-provider composition, recurrent counterfactual rollout, and action-scoring
  adapters.
- A configuration-only selection path through the existing self-service trainer.
- Positive, reduction, transformation, adversarial, installed-package, and complete
  regression evidence.

## Refusal conditions

Reject before producing model output when shapes, masks, units, frames, identities,
lineage, dimensions, timestamps, capabilities, mass/inertia, quaternions, timestep,
finite-value requirements, analytic-provider identity, or checkpoint integrity differ.
Reject unsupported action channels instead of silently padding them as valid.

## Claim boundary

Passing this round proves an implemented and trainable architecture, not trained
intelligence. It does not prove learned accuracy, generalization, calibration,
sim-to-real transfer, HIL, real-robot operation, safety certification, hard real time,
or physical execution authority. Actual training remains separately scored.

