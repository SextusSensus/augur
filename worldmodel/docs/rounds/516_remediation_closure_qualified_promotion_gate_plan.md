# Round 516 preregistration: remediation-closure-qualified promotion gate

## Objective

Require verified dependence-remediation closure before a post-remediation evidence
promotion decision can remove cluster blockers, while preserving every unrelated
persistence and non-reuse blocker.

## Required ABI resolution

ABI v180 will consume a post-remediation ABI v177 cluster-qualified promotion
certificate and summary together with the content-bound ABI v179 closure certificate
and summary. Their post cluster audit, policy, novelty strata, and unit lineage must
identify the same post-remediation evidence.

## Preregistered gates

1. bind ABI v177 and ABI v179 certificates and summaries by exact content;
2. require both layers to reference the same post-remediation cluster audit;
3. require matching strata, novelty masks, and cluster-policy lineage;
4. allow cluster blockers to clear only where ABI v179 closure is attained;
5. preserve persistence, regression, non-reuse, and layer blockers unchanged;
6. show genuine closure removes the parent/generator blockers but does not erase an
   independent persistence failure;
7. show add-only and partial closure remain promotion blockers independently;
8. reject cross-run joins, closure substitution, result mutation, aliases, and
   non-deterministic output;
9. distinguish unavailable upstream evidence from output-capacity abstention; and
10. deny independence, causal learning, generalization, safety, controller, hardware,
    runtime, and execution authority.

## Planned fixtures

The genuine-replacement fixture will use the Round 515 post evidence and must remove
cluster-axis blockers while retaining the composed stratum's independent persistence
blockers. Add-only closure must retain both cluster blockers; parent-only closure must
retain the generator-process blocker alone.

## Claim boundary

Passing will prove only a fail-closed finite evidence-promotion conjunction after
declared remediation. It will not prove that the cluster ontology is complete or that
the system is safe to control hardware.
