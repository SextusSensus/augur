# Round 195 - Session-Cluster Bootstrap Topology Uncertainty

The analytical Gauntlet applies a deterministic bootstrap to whole source
sessions and reruns the complete Round 194 selector in every replicate. It
reports percentile intervals for all coordinate scales, connectivity radius,
and support radius, plus selection-success and baseline-topology recovery
frequencies.

Qualification is conjunctive: at least 90% of replicates must select
successfully, at least 90% must recover the two-component baseline topology, and
every baseline continuous parameter must lie inside its interval. Query records
and target labels remain unread. Identity tampering, source mutation, too few
replicates, and activation attempts are refused.

The result quantifies sensitivity to the four analytical source sessions. It
cannot compensate for missing external session diversity or prove population
and real-world bootstrap validity.
