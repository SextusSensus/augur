# Round 617 plan: multistep action-conditioned scene rollout

Status: sealed; preregistered before implementation  
Target ABIs: v263 rollout / v264 sequence minimax bridge

## Objective

Roll ABI v261 action-conditioned physical consequences forward through a bounded
sequence of actions and observations. Round 616 handles one translational pair event;
this round will establish persistent causal state across avoid/contact/stop sequences
so planning can reason about “push, observe, then act again” rather than one isolated
impulse.

## Preregistered construction

For initial state \(x_0\), actions \(a_0,\ldots,a_{H-1}\), and optional fresh
observations \(o_{k+1}\), compute

\[
\hat x_{k+1}=F_{261}(x_k,a_k),\qquad
x_{k+1}=R(\hat x_{k+1},o_{k+1}),
\]

where reconciliation may narrow state only from fresh sealed evidence. Predicted
states cannot masquerade as observations. Every step retains its parent state,
action, contact/impulse, energy, uncertainty, and observation lineage.

## Gates

1. A minimum three-step push-observe-stop sequence produces a complete causal state
   chain with exact parent identities and no state teleportation.
2. A no-contact sequence preserves object momentum; repeated contacts conserve total
   momentum and obey per-step energy bounds.
3. Fresh observation reconciliation corrects later state without rewriting earlier
   predictions; missing or stale observation leaves uncertainty nondecreasing.
4. Alternative action sequences feed the action-conditioned minimax bridge and can
   change the selected plan because of their multi-step consequences.
5. Action/observation order, time translation, rigid-frame transformation, replay,
   and uncertainty monotonicity pass where physically applicable.
6. Broken parent lineage, time reversal, stale evidence presented as fresh, missing
   mass, invalid contact, NaNs, overflow, tampering, and aliases fail atomically.
7. Strict build, installed exported-symbol C consumer, metadata, header parity,
   predecessor chain, and full regression suite pass.

## Claim boundary

This round will establish bounded analytical multi-step pair interaction with fresh
observation reconciliation. It will not establish learned dynamics, simultaneous
multicontact, articulated/deformable physics, long-horizon stability, calibrated
probability, safety certification, real-time control, hardware validation,
controller authority, or execution.
