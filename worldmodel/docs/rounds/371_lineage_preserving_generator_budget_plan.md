# Round 371 preregistration: lineage-preserving generator budget

## Motivation

Round 370 proves that ABI v38's refined boundary introduces genuinely new correlation
loss. ABI v34 ranks each cell independently, so a generator important to temporal
continuity may be discarded even when its local normalized magnitude is not among the
largest two. ABI v41 will test a bounded lineage-aware selection policy.

## Proposed policy

For each source set after order zero, derive the exact predecessor-propagated generator
map. A current generator is lineage matched when its ID and both coefficients equal the
Taylor-propagated predecessor values. Within the existing four-generator output budget:

1. reserve two slots for pure Q/J remainder axes;
2. rank lineage-matched nonreserved generators before unmatched generators;
3. within each class, rank by ABI v34's dimensionless squared score and ID tie break;
4. preserve the best two correlated generators; and
5. box all remaining absolute Q/J radii conservatively.

Order-zero cells use ABI v34's existing score rule. If fewer than two lineage matches
exist, unmatched generators fill the remaining correlated slots. This policy does not
increase fixed capacity and does not assume a shared ID proves coefficient continuity.

## Competing baseline

Every fixture will be evaluated against unchanged ABI v34. ABI v41 must report whether
its selected set differs, its total discarded radii, transition-matched generator count,
the ABI v40-defined exact-lineage novel-loss maximum, and the downstream containment
result. Because ABI v35 and ABI v40 deliberately byte-replay ABI v34, they cannot ingest
a non-ABI34 selection certificate. ABI v41 will therefore independently recompute their
frozen containment and exact-lineage recurrence over its candidate sets and embed the
unchanged ABI v34 certificate as baseline. This is not a relaxation of either formula;
it is an explicit comparative ABI boundary. A policy is not an
improvement merely because it preserves more IDs; it must remain conservative and reduce
the declared novel-loss metric without breaking containment.

## Preregistered gates

1. order-zero output is identical to ABI v34;
2. exact predecessor-matched correlations outrank unmatched correlations downstream;
3. fewer-than-two lineage matches fill deterministically from local score ranking;
4. exhaustive discarded corners remain inside output axis boxes;
5. ABI v35 containment remains certified and ABI v40 novel loss is lower on a
   nondegenerate boundary fixture;
6. hybrid ambiguity remains an atomic abstention;
7. cell, predecessor, generator, frame, unit, and provenance lineage binding;
8. coefficient mismatch, duplicate IDs, impure remainder, order, nonfinite,
   certificate, capacity, and alias failures are atomic;
9. source permutation and allowed sign representation preserve set-indexed geometry; and
10. deterministic replay, fixed allocation, rollback, package, C17, timing, and authority.

## Decision rule

ABI v41 passes only if it lowers ABI v40's novel-loss maximum on the frozen boundary
fixture while preserving every conservative enclosure and nested transition certificate.
If lineage priority worsens the metric or violates containment, the round fails rather
than changing the fixture or metric after observation.

## Claim boundary

Passing would establish one bounded lineage-aware generator-selection improvement. It
would not prove globally optimal reduction, monotone iterative refinement, convergence,
arbitrary-dimensional covariance, WCET, hardware safety, deployment, or execution
authority.
