# Round 512 preregistration: cross-cycle dependence-cluster audit

## Objective

Determine whether nominally distinct and non-reused evidence units share acquisition
clusters or common causes that reduce their effective evidential diversity. Distinct
unit IDs must not be interpreted as statistical independence.

## Scientific object

For every acquisition unit, bind predeclared cluster identities for collection batch,
operator or controller, environment instance, simulator or hardware instance, parent
dataset, generator process, and temporal campaign. Compute exact unique-cluster counts,
maximum multiplicities, and cluster reuse across cycles for every novelty stratum.

## Required ABI resolution

ABI v176 will consume content-bound ABI v174 non-reuse evidence, its acquisition
manifest and policy, plus a presealed dependence-cluster manifest and sufficiency
policy. It will report observed cluster diversity and dependence exposure without
claiming probabilistic independence.

## Preregistered gates

1. bind ABI v174 certificate/summary, acquisition manifest, and non-reuse policy;
2. bind every unit to the exact same cycle, stratum, novelty mask, and unit identity;
3. require canonical unit order and complete one-to-one cluster coverage;
4. compute exact distinct-cluster counts and maximum cluster multiplicities;
5. expose cross-cycle common-cluster reuse despite unique acquisition-unit IDs;
6. evaluate preregistered per-axis cluster-diversity thresholds independently;
7. preserve simultaneous insufficiencies rather than collapsing them;
8. reject omission, duplication, permutation, threshold relaxation, identity
   substitution, and cross-run evidence;
9. distinguish unavailable cluster lineage from capacity, reject aliases, and prove
   byte determinism;
10. deny statistical independence, unbiased sampling, causal training effect, future
    persistence, generalization, safety, and execution authority.

## Planned fixture

Use all-fresh acquisition units so ABI v174 non-reuse passes. Give embodiment units
distinct batches and environment instances across cycles. Give composed-novelty units
unique unit IDs but one shared parent-dataset and generator-process cluster; ABI v176
must expose the shared dependence and fail the corresponding cluster sufficiency.

## Claim boundary

Passing will prove only exact cluster accounting against declared identities and
thresholds. It will not prove statistical independence, causal sufficiency, unbiased
sampling, training causality, future behavior, safety, or execution readiness.
