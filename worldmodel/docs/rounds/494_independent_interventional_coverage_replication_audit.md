# Round 494: independent interventional-coverage replication audit

## Result

PASS. ABI v158 aggregates content-bound ABI v157 held-out coverage audits across
declared-independent acquisition batches while preserving every batch result.
Pooled coverage is computed from integer covered/trial counts, never by averaging
rounded percentages.

The focused fixture produced:

| Batch | Covered / held out | Exact coverage | Meets `1/2` floor |
|---|---:|---:|---:|
| 1 | 1 / 2 | `1/2` | yes |
| 2 | 2 / 2 | `1/1` | yes |
| pooled | 3 / 4 | `3/4` | n/a |

The exact heterogeneity interval was therefore `[1/2, 1/1]`. When the floor was
raised to `3/4`, batch 1 remained present as a valid negative replication and the
audit reported that not every batch met the floor.

## Verification

- Native C/C++ suite: 161/161 passed.
- Focused ABI v158 verifier: all nine gates passed.
- Batch, session, source-family, time-block, seal, acquisition partition, and
  fit/calibration/held-out partition lineage are explicit.
- Embedded episode, intervention-source, observation, state, ABI v156 calibration,
  intervention-audit, action-transition, and reference-transition identities are
  checked for cross-batch duplication.
- Per-batch fractions, pooled counts and fraction, minimum coverage, and maximum
  coverage use exact checked integer/rational arithmetic.
- Batch-order permutations produce byte-identical canonical certificates.
- Unavailable ABI v157 audit, insufficient batch count, insufficient source-family
  diversity, incomplete stratum correspondence, and contaminated declared lineage
  return distinct accepted abstentions `1` through `5`.
- Copied embedded evidence, noncanonical floor, altered upstream summary,
  inconsistent coverage fraction, reserved fields, and output aliasing reject
  atomically.
- Package version 1.58.0 exposes ABI v158.
- The independently configured installed-package C example compiled, linked, and
  ran with hardware and execution authority disabled.
- Installed and source ABI v158 headers are byte-identical (SHA-256
  `C52A951A5ACEDEE1FEC8A36AC5155543F6CB33D8847CF694BFFE0B37CE6048A3`).

Machine-readable evidence is in
`data/round-494-independent-interventional-coverage-replication-audit.json`.

## Claim boundary

Passing establishes only the reported finite per-batch and pooled empirical
coverage for the supplied declared-independent batches. Disjoint identifiers can
detect obvious reuse but do not prove statistical independence, iid sampling, or
population representativeness. The result does not prove future or guaranteed
coverage, transport, universal causal correctness, model truth, safety, hardware
approval, controller authority, or execution authority.

