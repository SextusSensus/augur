# Round 494 preregistration: independent interventional-coverage replication audit

## Objective

Determine whether ABI v157 held-out coverage behavior replicates across multiple
independently acquired and sealed intervention batches. A single held-out partition
can reveal misses but cannot establish that its observed coverage is stable across
sources, collection sessions, sites, or time blocks.

For replication batch `b` and physical stratum `g`, preserve the exact pair

\[
(C_{bg},N_{bg}),
\]

where `C` is the covered count and `N` is the held-out count. Aggregate counts may
be reported only after every batch has the same preregistered physical stratum and
the batches remain separately inspectable.

## Preregistered gates

1. content-bind every ABI v157 certificate and summary plus its acquisition batch,
   site, session, source-family, time-block, sealing, and partition identities;
2. require at least two declared replication batches and a configurable minimum
   number of independent source families per physical stratum;
3. require globally disjoint episodes, intervention sources, observations, states,
   transition hypotheses, upstream intervention audits, and all fit/calibration/
   held-out partitions across batches;
4. reject a row-level relabel, copied certificate, overlapping time block, shared
   intervention source, or shared acquisition session as independence evidence;
5. require identical `alpha`, model version, regime, embodiment, action space,
   horizon, evidence domain, assignment mechanism, entity, quantity, component,
   and unit before placing batch results in the same comparison stratum;
6. preserve each batch's exact bound, covered count, held-out count, and reduced
   empirical coverage fraction; never average already-rounded coverage values;
7. compute pooled covered and trial counts with checked integer addition, reduce the
   pooled fraction canonically, and retain every contributing batch identity;
8. report heterogeneity exactly as the minimum and maximum batch coverage fractions
   plus whether every batch meets a preregistered rational coverage floor;
9. treat a below-floor batch as a valid negative replication result, not malformed
   input, and forbid its removal or post-hoc replacement;
10. return distinct accepted abstentions for unavailable ABI v157 audit,
    insufficient batch count, insufficient source-family diversity, incomplete
    stratum correspondence, and contaminated replication lineage;
11. reject crossed strata, altered upstream summaries, count/fraction inconsistency,
    overflow, duplicate identities, hidden fields, reserved fields, and aliases
    atomically;
12. produce byte-identical output under batch and row permutations that preserve
    the same identified evidence collection;
13. expose deterministic C17 ABI v158 while denying source independence as a proven
    fact, population representativeness, future or guaranteed coverage, transport,
    universal causality, model truth, objective validity, safety, hardware approval,
    controller authority, and execution authority.

## Claim boundary

Passing will establish only whether the supplied finite, declared-independent
replication batches exhibit the reported per-batch and pooled empirical coverage.
Metadata and disjoint identities can detect obvious dependence but cannot prove
statistical independence or population representativeness. No result will itself
qualify a model for deployment or authorize a physical action.

