# Round 508: authenticated evidence-remediation closure audit

## Result

**PASS — ABI v172, package 1.72.0.**

Round 508 compares sealed baseline and follow-up ABI v171 remediation manifests
under unchanged promotion-policy and diversity-plan identities. It reports exact
closed, remaining, and regressed deficit counts without attributing causality.

## Closure arithmetic

For every deficit dimension:

```text
closed    = max(0, baseline - followup)
remaining = followup
regressed = max(0, followup - baseline).
```

A follow-up stratum is fully closed only when all numeric deficits are zero, its
dependence policy is resolved, and its follow-up ABI v170 result is promotable.
Partial improvement remains partial.

## Sealed fixture

The follow-up retained zero deficits for task and regime novelty, fully closed
embodiment novelty, and reduced composed novelty to `[1,1,1,0]`.

```text
fully closed follow-up strata: task, regime, embodiment (3)
partially closed: composed novelty
family closed: false
```

A separate fixture introduced one authentication deficit into the previously clean
task stratum. ABI v172 preserved it as a regression of one.

## Refusal evidence

ABI v172 rejects promotion-policy changes, diversity-plan changes, novelty-mask
replacement, fabricated follow-up reductions, stratum omission, blocker
substitution, baseline identity edits, expected-follow-up identity mismatch,
nonzero reserved fields, and output aliasing. Unavailable evidence and capacity
insufficiency are distinct accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `175/175` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v172 header SHA-256:
  `4F522B01A3FB21B6CABA350D6321A2F331159C9B1268F51274FE6CF2120024B4`
- machine-readable record:
  `data/round-508-authenticated-evidence-remediation-closure-audit.json`

## Claim boundary

This round proves arithmetic closure only under unchanged sealed policies. It does
not prove that training caused improvement, that closure will persist, that the
system generalizes, or that physical deployment is safe or authorized.

Project completion remains false.
