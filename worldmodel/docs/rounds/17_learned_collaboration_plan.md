# Round 17 Learned Collaboration Plan

Date frozen: 2026-08-09

Status: **executed and accepted narrowly with 7/7 checks; broad learned
collaboration remains unproven; see `17_learned_collaboration.md`**

## Why This Round Exists

Round 16 demonstrates that revisioned shared state prevents conflict and lost
progress in one engineered workflow. It does not learn coordination and cannot
support a broad collaboration claim. Round 17 tests whether a trainable policy
can rank actor-work assignments and handoffs across varied work graphs under
partial, delayed, and failure-affected state.

## Scientific Question

Can a compact learned assignment/handoff ranker trained on several structured
coordination graph families generalize to unseen graphs and a held-out safety-
interruption family, improve decision regret and coordination waste over
declared heuristics, and remain close to a full-state engineered oracle without
making unsafe assignments?

## Dataset

Generate complete event trajectories for five families:

1. dependency chains;
2. fork-join parallel work;
3. exclusive-resource contention;
4. actor capability substitution;
5. safety interruption and handoff.

The safety-interruption family is excluded from training and validation. Graph
sizes range from 4-20 work items and 3-8 actors. Costs, capabilities,
dependencies, resources, uncertainty, actor failures, progress, observation
delay, and missing shared fields vary by seed. Entire graphs—not individual
decisions—belong to one split.

The full-state engineered coordinator produces a feasible reference decision
and cost-to-completion label. This is supervision, not proof: test outcomes are
measured by executing the learned decisions in the event simulator. Test graphs
must never affect normalization, model selection, thresholds, or calibration.

## Model Boundary

For every feasible actor-work pair, construct features describing:

- dependency readiness and remaining depth,
- actor capability match and availability belief,
- assignment and expected handoff cost,
- resource contention and ownership,
- work progress and remaining constraints,
- uncertainty, observation age, and missingness,
- graph size and local connectivity,
- safety disposition.

Begin with a linear pairwise ranker and a small two-layer ranker. The model
predicts decision utility and uncertainty; a hard safety/capability/resource
mask remains independently engineered. Learning may rank safe feasible choices
but cannot override an infeasible or unsafe disposition.

## Comparators

- full-state engineered coordinator: oracle-style upper reference;
- assignment-cost heuristic with the same hard masks;
- stale private-state policy from Round 16;
- learned ranker without graph/context features;
- learned ranker without observation-age/missingness features.

The learned model is not required to beat the full-state oracle. It must remain
within 10 percentage points of its held-out completion rate while improving
regret, conflict, or rework over non-oracle baselines.

## Frozen Gates

- at least 90% assignment accuracy on source-family test graphs;
- at least 85% completion on held-out safety-interruption graphs;
- held-out completion no more than 10 percentage points below the full-state
  engineered reference;
- conflict-rate ratio at most 0.50 and rework ratio at most 0.75 versus stale
  private state;
- zero unsafe assignments after the independent mask;
- decision-regret ratio at most 0.80 versus the cost-only heuristic;
- removing graph/context features increases regret by at least 10%;
- three training seeds reproduce the qualitative conclusion.

Report bootstrap or Wilson intervals, performance by graph family and size,
failure/handoff subsets, learning curves, every gate failure, and cases where
the engineered coordinator is better.

## Claim Boundary

Passing would support learned structured collaboration across the declared
synthetic graph families. It would not prove language-based teamwork,
human-robot collaboration, decentralized consensus, adversarial networking,
physical multi-robot coordination, general social intelligence, or production
readiness.

## Planned Artifacts

- `src/collaboration_learning.py`: features, rankers, uncertainty, and safe
  decision adapter;
- `experiments/17_learned_collaboration_harness.py`: dataset, training,
  execution, baselines, ablations, and reproduction Gauntlet;
- `data/round-17-learned-collaboration.json`: machine evidence;
- `checkpoints/round-17-collaboration-v0_1.json`: safe serialized weights;
- `docs/rounds/17_learned_collaboration.md`: result and critic report.
