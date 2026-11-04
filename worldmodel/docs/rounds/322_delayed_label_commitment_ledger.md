# Round 322: delayed-label commitment ledger

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-322-delayed-label-commitment-ledger.json`.

## Method and evidence

Before a reference label is visible, each event commits its calibration ID,
device/version/regime, original sequence, timestamps, prediction digest, and
dispatched bound into a SHA-256 hash chain. Labels can arrive out of order, but
the coverage e-process drains only the longest resolved-or-censored prefix in
original event order.

- Resolving event 2 first processes zero monitoring events.
- Resolving event 0 processes one and remains blocked by event 1.
- Resolving event 1 drains events 1 and 2; final state equals in-order arrival.
- Duplicate, conflicting, wrong-artifact, pre-commitment, and missing-commitment
  labels reject.
- Three resolved plus two censored events yield completion `0.6`; only three
  outcomes reach the monitor, and dispatch returns
  `abstained_insufficient_label_completion`.
- Three delayed exceedances preserve Round 321's sticky
  `abstained_coverage_drift_alarm`.
- Hash-chain replay, finite work, source/prior hashes, and non-granting authority
  pass.

## Claim boundary

This establishes auditable delayed labeled monitoring and explicit missing-label
abstention. It does not infer unlabeled errors, justify missing-at-random
assumptions, validate reference truth, guarantee hardware safety, or grant
authority.

