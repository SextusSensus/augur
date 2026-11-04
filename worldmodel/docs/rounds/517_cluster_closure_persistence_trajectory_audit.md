# Round 517: cluster-closure persistence trajectory audit

## Result

**PASS — ABI v181, package 1.81.0.**

Round 517 evaluates verified dependence-cluster closure across chronological cycles
whose closure, post-cluster, and non-reuse certificates are all content-distinct. A
different wrapper cycle ID cannot make one certificate count as longitudinal evidence.

## Observed finite persistence

The positive control closes parent-dataset and generator-process axes in four fresh
cycles. Its current and maximum consecutive full-closure runs are both four, meeting
the presealed threshold of four.

The principal negative follows `closed, closed, generator regression, recovered`.
Its full current run is one and maximum run is two. Parent-dataset closure remains
continuous for four cycles, while generator-process closure has current run one,
maximum run two, a late regression, and a recovery. Current closure therefore does
not erase regression history.

## Refusal and abstention evidence

ABI v181 rejects certificate repackaging, duplicate post-cluster or non-reuse
certificates, non-increasing cycle times, threshold relaxation without matching
presealed semantics, identity substitution, novelty-mask changes, invalid reserved
fields, and output aliasing. An unavailable cycle and output-capacity insufficiency
remain distinct accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 10/10 gates
- native regression: `184/184` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v181 header SHA-256:
  `030C10D5978A89A0E69A822FD29846A6C144882BA31DC441B07F202DF58F0017`
- machine-readable record:
  `data/round-517-cluster-closure-persistence-trajectory-audit.json`

## Claim boundary

This round proves observed finite closure persistence only across the exact sealed
cycles. It does not prove statistical independence, causal training effects,
indefinite future persistence, promotion eligibility, generalization, safety,
controller validity, hardware approval, or execution readiness.

Project completion remains false.
