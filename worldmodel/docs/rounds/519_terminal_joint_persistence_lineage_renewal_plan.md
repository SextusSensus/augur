# Round 519 preregistration: terminal joint-persistence lineage renewal

## Objective

Construct and verify a terminal post-remediation evidence chain in which the non-reuse
certificate used for renewed promotion derives from the exact positive authenticated
evidence-persistence certificate accepted by ABI v182.

## Scientific necessity

Cycle alignment establishes that evidence and cluster persistence were observed
together, but it does not by itself prove that the terminal non-reuse certificate was
derived from the accepted evidence-persistence certificate. Promotion renewal must
bind this lineage explicitly rather than infer it from timestamps.

## Required ABI resolution

ABI v183 will consume the ABI v182 certificate and summary, its evidence and cluster
trajectory manifests, the terminal ABI v174 non-reuse certificate and summary plus
acquisition manifest and policy, and the terminal ABI v176 cluster certificate and
summary. It will verify exact terminal derivation before issuing a renewal-eligible
research evidence status.

## Preregistered gates

1. bind ABI v182 and both source trajectory manifests by exact content;
2. require family-level joint persistence in the positive path;
3. require terminal non-reuse trajectory identity to equal the ABI v182 evidence
   certificate identity;
4. require terminal cluster audit to consume that exact non-reuse certificate;
5. bind the terminal cycle and non-reuse identities from the alignment manifest;
6. require terminal non-reuse and cluster policies to remain content-identical;
7. reject a terminal chain derived from the old negative persistence certificate;
8. reject wrapper-only cycle alignment, cross-run joins, aliases, and mutation;
9. distinguish unavailable evidence from output-capacity abstention; and
10. deny causal training effect, future persistence, action promotion, safety,
    controller, hardware, runtime, and execution authority.

## Planned fixtures

The positive fixture will regenerate terminal non-reuse and cluster evidence from the
positive ABI v173 trajectory used by the joint audit. A lineage-negative control will
reuse the prior terminal cluster chain derived from the old regressed ABI v173
certificate; all cycle metadata will match, but ABI v183 must reject the derivation.

## Claim boundary

Passing will prove exact terminal evidence lineage after observed joint persistence.
It will still not authorize actions or hardware execution; a subsequent promotion
gate must preserve all remaining non-persistence blockers and safety boundaries.
