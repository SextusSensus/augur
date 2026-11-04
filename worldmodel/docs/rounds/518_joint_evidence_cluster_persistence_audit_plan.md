# Round 518 preregistration: joint evidence-and-cluster persistence audit

## Objective

Require authenticated evidence-deficit closure and dependence-cluster closure to
persist together across fresh chronological cycles before the remaining persistence
and regression blockers can be reconsidered.

## Required ABI resolution

ABI v182 will consume content-bound ABI v173 authenticated-remediation persistence
evidence and ABI v181 cluster-closure persistence evidence, plus a presealed cycle
alignment manifest. It will report their conjunction per novelty stratum without
allowing success in one persistence dimension to substitute for failure in the other.

## Preregistered gates

1. bind ABI v173 and ABI v181 certificates and summaries by exact content;
2. bind cycle IDs and evaluation times through a presealed alignment manifest;
3. require fresh non-reuse identities for aligned post-remediation cycles;
4. report evidence persistence and cluster persistence independently per stratum;
5. require both dimensions for joint persistent closure;
6. preserve evidence late regression when cluster closure remains stable;
7. preserve cluster regression when authenticated evidence closure remains stable;
8. reject partial alignment, certificate replay, threshold relaxation, cross-run
   substitution, aliases, and non-deterministic output;
9. distinguish unavailable evidence from output-capacity abstention; and
10. deny causal training effect, indefinite future persistence, promotion,
    generalization, safety, controller, hardware, and execution authority.

## Planned fixtures

The positive fixture will align four fresh cycles where both authenticated evidence
closure and cluster closure persist. Two orthogonal negatives will regress only the
authenticated evidence dimension or only the generator-process cluster dimension.
Neither may receive joint persistent closure, even if the other dimension remains
perfect across all four cycles.

## Claim boundary

Passing will establish only a finite conjunction over the declared aligned cycles. It
will not prove future behavior or directly authorize promotion; a later gate must
consume this joint evidence while preserving every unrelated blocker.
