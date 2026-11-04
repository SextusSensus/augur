# Round 206 Plan: Cross-Client Witness Consistency

## Mathematical basis

With three witnesses and quorum size two, any two quorums intersect because
`|Q1 intersection Q2| >= 2 + 2 - 3 = 1`. Intersection alone does not prevent a
Byzantine witness from signing both branches. Clients must exchange checkpointed
journals so incompatible signatures become evidence of equivocation.

## Preregistered rule

Each client observation must independently pass Round 205 journal and checkpoint
verification. For every pair of observations, the shorter entry-hash sequence
must be an exact prefix of the longer. Compatible observations select the unique
maximum head. Any non-prefix pair suspends consistency and reports all witnesses
that signed both incompatible checkpoints. Conflicts never choose a branch.

## Gates

Accept equal heads and legitimate epoch advancement, including a stale client
whose journal is a valid prefix. Reject duplicate clients and malformed local
observations. Detect same-epoch and later-epoch forks, identify the quorum
intersection witness, remain order invariant, and grant no runtime or hardware
authority.

## Boundary

Gossip observations and keys are deterministic fixtures. Detection requires at
least two observations to meet; an isolated stale client cannot infer a newer
head. No network delivery, Byzantine availability, production custody, physical
truth, model quality, or deployment authority is demonstrated.
