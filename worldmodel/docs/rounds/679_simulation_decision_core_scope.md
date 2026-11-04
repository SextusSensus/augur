# Round 679: Simulation Decision Core Scope

Status: scope and acceptance contract frozen  
Core decision milestone: **60.00%**  
Legacy broad research-to-product ledger: **97.34% (preserved, no longer controlling this milestone)**

## The priority

The core question is now:

> Given the information available now, can the model choose a useful physical action,
> observe what changed, and make the next choice?

Physical deployment is not required to answer that question. The core will be evaluated
in simulation using structured physical state rather than images or video. Hardware-in-
the-loop, real robots, raw-sensor perception, and deployment approval remain valuable
future extensions, but they cannot block completion of this milestone.

## What counts as a decision

A decision is not merely a next-state prediction or a label. For every decision cycle,
the system must:

1. receive current structured state, bounded memory, the goal, embodiment constraints,
   and the feasible candidate actions;
2. predict the relevant consequence of every candidate without reading its true future;
3. score the candidates, express uncertainty, and select one action or abstain;
4. execute the selected action in the simulator;
5. ingest the newly observed state and repeat.

The operational loop is:

`state + memory + goal + constraints -> counterfactual rollouts -> ranked action -> simulated execution -> new state`

## What is already proved

Round 676 provides accepted protected evidence for a substantial part of the core. A
trained, ranked, action-conditioned ensemble was evaluated on 90 fresh episodes over
PickCube, PushCube, and PegInsertionSide. It achieved `501/740 = 0.67703` matched-action
accuracy. Its 95% Wilson lower bound was `0.64250`, above the frozen eight-action chance
level of `0.125`, and its mean true-action score advantage was positive at `0.069334`.
All 12 preregistered gates passed and independent recomputation passed 20/20 checks.

That is evidence that the model uses state and action information to distinguish
physical consequences. It does not yet establish online, goal-directed, repeated
decision-making. Round 679 keeps that distinction explicit.

## Completion gates and progress

| Gate | Weight | State | Meaning |
|---|---:|---|---|
| G1 Structured information contract | 10% | Complete | Inputs and leakage boundary are defined. |
| G2 Action-conditioned world model | 25% | Complete | Learned structured dynamics passed protected horizon tests. |
| G3 Fresh action discrimination | 25% | Complete | Selected-action evidence is above chance with positive advantage. |
| G4 Online closed-loop decisions | 20% | Pending | Decide, execute, observe, update, and repeat on fresh episodes. |
| G5 Four-way comparison | 15% | Pending | Compare our model, TD-MPC2, task policy, and analytic persistence fairly. |
| G6 Reproducible decision demo | 5% | Pending | Package one-command runs, traces, and an understandable visualization. |

The evidence-weighted core progress is **60.00%**. This lower number does not erase the
older 97.34% ledger. It measures a newly frozen question: whether we have demonstrated
an operational decision-making core, not how much infrastructure exists.

## Acceptance boundary

Core completion requires fresh, leakage-free, multi-step simulator evidence across at
least three tasks and 30 episodes per task. The system must produce finite outputs,
update its decision after state changes, remain consistent when candidate order is
permuted, avoid collapsing to a constant action, retain a Wilson lower bound above
chance, achieve positive selected-action advantage, and outperform the preregistered
persistence/analytic controller on the primary decision metric.

The four-way study must report every model. Our model does not have to beat every
specialist on every task to prove it can decide. TD-MPC2 and the task-specific policy
show where the general reasoning core is strong or weak; persistence is the minimum
competence boundary.

## Next implementation step

The G4 development runner is now implemented around the already trained Round 676
ensemble. Its first live preflight ran one episode per task and three decisions per
episode. All nine decisions were frozen before simulator execution, all candidate-order
checks preserved the selected physical action, every execution changed the structured
state, and every episode used multiple selected actions. The report ID is
`cbd4a43df0b9bf8d3495e5b4d3f0d8fc668799f9422a2127933a9c4436ef5bb7`.

The evaluator was then strengthened with post-freeze eight-action counterfactual
execution, an eight-step model rollout, and an eight-control-tick decision interval.
This preserved the custody and execution invariants but produced a **negative decision-
quality preflight**: oracle match accuracy was `2/9 = 0.22222`, mean selected true
advantage was `-1.08102`, mean oracle regret was `1.26570`, and only two of three
episodes changed selected actions.

This result must not be hidden behind the earlier Round 676 accuracy. Round 676 proved
causal action identification given a known transition; it did not prove goal-directed
online action selection. The 90-episode G4 campaign is therefore paused before opening.
The next research step is to repair the goal-conditioned decision objective on
development episodes, without changing the frozen G4 acceptance thresholds.
