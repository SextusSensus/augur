# Round 17 Learned Collaboration Ranking

Date: 2026-08-09

## Decision

Round result: **7/7 PASS**  
Accepted boundary: **compact learned actor-work ranking across declared
synthetic collaboration graphs with independent hard safety masks**  
Broad learned collaboration: **not yet accepted**  
Project completion: **false**

## Question And Boundary

Round 16 used an engineered coordinator on one graph template. Round 17 asks
whether a trainable utility ranker can learn actor-work and handoff preferences
from structured graph context, generalize to a held-out safety-interruption
family, improve over cost-only and stale-private baselines, and remain close to
a full-state engineered reference.

Learning never overrides feasibility. Capability, current availability, actor
safety, and exclusive actor/resource occupancy are hard masks. The model ranks
only feasible choices. Zero unsafe assignment is therefore a property of the
combined learned-plus-engineered system, not of the learned weights alone.

## Dataset And Split

Four source families are used for fitting and selection: chain, fork-join,
exclusive-resource, and capability-substitution graphs. The safety-interruption
family is excluded from training, validation, normalization, and model
selection.

| Split | Complete graphs |
| --- | ---: |
| training | 800 |
| validation | 200 |
| source-family test | 400 |
| held-out safety interruption | 100 per seed |

Training contains 24,170 feasible actor-work samples. Graphs contain 4-20 work
items and 3-8 initial actors, with varied costs, overlapping capabilities,
dependencies, resources, uncertainty, missing context, observation age, and
interruptions. Whole graphs remain within one split.

## Model And Objective

The 19 structured inputs include actor cost and flexibility, future capability
demand, alternatives, scarcity interaction, failure probability, work
criticality and uncertainty, observation age/missingness, graph size, ready
work, resource contention, actor load, and graph-family indicators.

The supervised target is a declared engineered cost containing linear and
nonlinear cost-criticality and failure-uncertainty interactions. A linear ridge
ranker and fixed-feature two-layer ranker are selected on validation assignment
accuracy, with parameter count as the tie-breaker.

| Candidate | Parameters | Validation accuracy |
| --- | ---: | ---: |
| linear pairwise ranker | **20** | **100.00%** |
| fixed two-layer ranker | 481 | 89.88% |

The selected linear model obtains 99.94% assignment accuracy on untouched
source-family test graphs. Its 25, 50, 100, and 200 episode-per-family learning
curve is already flat at 99.94%, which exposes the low statistical difficulty
of this designed supervision.

## Held-Out Safety-Interruption Execution

Three independently generated training/test seeds each execute 100 held-out
graphs. Every policy eventually completes every graph, so completion is not the
differentiating result.

| Seed | Learned assignment accuracy | Learned regret | Cost-only regret | Learned / oracle cycles | Private cycles |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1701 | 100.000% | 0.000000 | 1528.52 | 5.20 / 5.20 | 12.47 |
| 1702 | 99.918% | 0.001929 | 1444.55 | 5.19 / 5.19 | 12.17 |
| 1703 | 99.845% | 0.000212 | 1566.87 | 5.06 / 5.06 | 12.88 |

Learned completion is 100/100 per seed with Wilson 95% interval [96.30%,
100%]. Learned regret is at most 0.00014% of cost-only regret. It makes zero
unsafe assignments, conflicts, or rework because hard masks and shared state
remain active.

The stale-private comparator also completes every graph but requires 12.17-
12.88 cycles on average, versus 5.06-5.20 learned, and produces 6,204-7,136
conflict attempts and 1,551-1,784 units of a declared 0.25-per-conflict rework
proxy. Those counts are simulator accounting quantities, not measured human or
robot labor.

### Held-Out Handoff Ranking

For each of the 300 safety-interruption graphs, an active actor is made unsafe
and the learned model ranks safe capable replacements. It matches the oracle
replacement on 100% of cases across all three seeds with zero learned regret,
versus 49-54% match and 194.08-209.56 regret for cost-only selection. The
replacement choice is learned; transfer of progress, uncertainty, remaining
constraints, and resource ownership is an engineered contract and succeeds on
300/300 cases. This distinction prevents context serialization from being
misreported as learned behavior.

## Ablation

Removing capability flexibility, future demand, alternatives, scarcity,
graph-size, ready-count, and resource-contention features leaves completion
unchanged but lowers assignment accuracy from 100% to 78.83% and adds 150.55
units of decision regret on the seed-1701 held-out set. Full context removes
100% of the regret introduced by this ablation.

## Reproducibility And Artifact Safety

- retraining reproduces weights bitwise and the intercept exactly;
- the 2,459-byte checkpoint round-trips predictions exactly;
- held-out family metadata is recorded and excluded from selection;
- zero normalization scale, wrong tensor shape, non-finite weight, and unknown
  schema version are rejected.

## Critic

This benchmark is intentionally structured and remains easier than real
collaboration:

- the label is generated by a declared engineered utility closely aligned with
  the supplied features;
- near-perfect accuracy with only 25 episodes per family indicates rule
  recovery rather than data-hungry emergent collaboration;
- the held-out family shares the same generator, capability vocabulary, and
  event simulator as source families;
- safety and feasibility success comes from independent hard masks;
- actors complete work instantaneously per simulated cycle;
- replacement ranking is learned, but handoff-context preservation remains an
  engineered invariant;
- observation delay and missingness affect features but no real network,
  sensor, or asynchronous execution is present;
- the stale-private comparator is valid for fragmented views but is not a
  modern decentralized-consensus algorithm;
- no language, human behavior, physical robot, or externally collected team
  data is used.

## Accepted Claim And Remaining Gap

Accepted: a compact supervised ranker recovers the declared collaboration
utility, uses graph context causally, generalizes within the synthetic generator
to held-out safety interruptions, and approaches the engineered reference while
hard masks prevent unsafe assignments.

Not accepted: broad learned collaboration, decentralized coordination,
human-robot teamwork, physical multi-robot operation, language coordination,
general social intelligence, or production readiness.

The same five critical project gaps remain. Round 17 advances—but does not
close—the broad learned-collaboration gap because evidence is synthetic,
feature-aligned, and generated by our own oracle.

## Artifacts

- `src/collaboration_learning.py`: graph generator, features, models,
  execution simulator, and safe checkpoint loader.
- `configs/round17_learned_collaboration.json`: frozen protocol and gates.
- `experiments/17_learned_collaboration_harness.py`: seven-case Gauntlet.
- `checkpoints/round-17-collaboration-v0_1.json`: selected 20-parameter ranker.
- `data/round-17-learned-collaboration.json`: complete evidence.

## Next Direction

The next useful software milestone is external dataset conversion and a
self-service onboarding workflow. It can introduce independently formatted
data and provide the substrate for a later external learned-collaboration or
robotics dataset, while an actual independent-user pilot remains a separate
human evidence requirement.
