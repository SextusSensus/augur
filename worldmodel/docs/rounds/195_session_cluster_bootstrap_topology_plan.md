# Round 195 - Session-Cluster Bootstrap Topology Uncertainty Plan

## Question

How uncertain are the source-derived coordinate scales, connectivity radius,
support radius, and component count when the finite source-session population is
perturbed?

## Resampling unit

The session is the independent resampling cluster. Individual context records
within a session are never sampled independently. For each deterministic
bootstrap replicate, draw the original number of sessions with replacement,
materialize distinct bootstrap-slot identities, and rerun the complete Round 194
selector on all records belonging to the drawn sessions.

## Preregistered report

Using at least 32 replicates, report percentile intervals for all four robust
coordinate scales, connectivity radius, and support radius. Report successful
selection frequency and the frequency with which the baseline connected-
component count is recovered. Qualification requires both frequencies to be at
least 0.90 and every baseline continuous parameter to lie inside its bootstrap
interval.

## Scope

The procedure consumes only the content-bound source sessions, the Round 194
selection, a frozen radius grid, bootstrap seed, and replicate count. It reads
no target query, target label, action, or hardware state. Four analytical source
sessions still provide weak population evidence; a bootstrap interval cannot
manufacture external diversity absent from those sessions.
