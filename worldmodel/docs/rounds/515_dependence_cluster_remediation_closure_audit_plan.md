# Round 515 preregistration: dependence-cluster remediation closure audit

## Objective

Verify that a post-remediation evidence set actually performs the prescribed
exclusions or replacements, adds genuinely novel declared clusters, and closes the
original dependence deficits under a fresh cluster audit.

## Required ABI resolution

ABI v179 will consume the content-bound ABI v178 remediation certificate and summary,
their baseline cluster manifest, and a post-remediation ABI v176 certificate, summary,
and cluster manifest. It will bind retained, removed, and newly introduced unit
lineage exactly.

## Preregistered gates

1. bind baseline remediation evidence and post-remediation cluster evidence by content;
2. require every prescribed baseline exclusion to be absent or explicitly replaced;
3. require every non-excluded baseline unit to remain identifiable when retention is
   declared;
4. identify new units without confusing relabeled baseline units for acquisitions;
5. verify new cluster IDs differ from prohibited baseline clusters on required axes;
6. recompute attained per-axis deficits and multiplicity closure exactly;
7. prove that an add-only counterexample fails while excess baseline units remain;
8. preserve partial closure independently across parent-dataset and generator axes;
9. reject omission, relabeling, cross-run substitution, policy changes, aliases, and
   non-deterministic output; and
10. deny persistence, independence, causal learning, promotion, generalization,
    safety, controller, hardware, and execution authority.

## Planned fixtures

The positive fixture removes or replaces baseline units `7`, `11`, and `15` and
introduces three units with fresh parent-dataset and generator-process clusters. A
negative add-only fixture introduces those clusters while retaining the original
overrepresented units; it must remain unclosed. A partial fixture repairs only the
parent-dataset axis and must leave the generator-process blocker visible.

## Claim boundary

Passing will prove closure only for the declared finite cluster policy and exact
post-remediation evidence. It will not prove longitudinal persistence or authorize
promotion until later gates consume this closure evidence.
