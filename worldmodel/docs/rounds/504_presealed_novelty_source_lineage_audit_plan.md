# Round 504 preregistration: presealed novelty source-lineage audit

## Objective

Detect pseudo-replication by binding every held-out endpoint to its physical or
virtual evidence source and acquisition session. Repeated outcomes produced by one
robot run, simulator seed, recording, operator sequence, or derived dataset must not
silently count as independent replication.

## Scientific object

For each ABI v166 endpoint `e_i`, preregister a source tuple

```text
S_i = (source_domain_id, acquisition_session_id, generator_seed_id,
       parent_dataset_id, embodiment_instance_id).
```

Within every required novelty stratum, compute exact multiplicities for source
domains and sessions. A declared source-diversity requirement is met only when the
number of distinct required source units reaches its sealed minimum and no endpoint
violates the declared dependence policy.

Distinct identifiers establish declared source separation; they do not themselves
prove stochastic independence.

## Required ABI resolution

ABI v168 will consume content-bound ABI v166 and ABI v167 evidence plus a
canonically ordered source-lineage manifest. Each row binds the endpoint ID, novelty
mask, all source-unit identities, provenance, and seal. The plan declares per-
stratum minimum domain and session diversity and whether repeated seeds, parents,
or embodiment instances are permitted.

## Preregistered gates

1. bind every ABI v166 endpoint and its preserved ABI v167 stratum result to exactly
   one source-lineage row;
2. require endpoint IDs and novelty masks to match both upstream certificates;
3. require nonzero source-domain, session, seed, parent, and embodiment-instance IDs;
4. compute exact per-stratum distinct-domain and distinct-session counts;
5. enforce sealed per-stratum diversity minima and dependence policies;
6. expose duplicate-source multiplicities without deleting correlated endpoints;
7. reject endpoint omission, duplicate lineage, source substitution, reordered rows,
   hidden rows, and post-seal edits;
8. distinguish unavailable upstream evidence from certificate-capacity insufficiency;
9. reject identity mismatch and output aliases and prove byte determinism;
10. deny stochastic independence, identical distribution, source representativeness,
    arbitrary-environment generalization, safety, and execution authority.

## Planned fixtures

Use the Round 503 four-stratum, sixteen-endpoint fixture. Give the task and regime
strata sufficient distinct source domains and sessions; deliberately reuse a source
unit in the embodiment and composed strata. Preserve all outcomes and report the
exact source-diversity failures. Test forged unique IDs, omitted endpoints, lineage
permutation, and policy changes after sealing.

## Claim boundary

Passing will prove only declared source-lineage completeness and finite diversity
relative to explicit policies. It will not prove that identifiers correspond to
causally independent sampling processes or that the sources represent deployment.
