# Round 501: presealed factorial benchmark-coverage audit

## Result

**PASS — ABI v165, package 1.65.0.**

Round 501 verifies that a sealed ABI v164 acceptance suite covers every cell of a
declared finite task × physical-regime × embodiment design exactly once. It rejects
the common but invalid substitution of "all tests we happened to include" for
"complete coverage of the benchmark we preregistered."

## Scientific object

For sealed, nonempty, strictly ordered axis sets `T`, `R`, and `B`, ABI v165
constructs

```text
F = T × R × B,
|F| = |T| |R| |B|.
```

The endpoint at canonical index `i` must equal the task-major,
regime-middle, embodiment-inner cell `F[i]`. The manifest must contain exactly
`|F|` endpoints. Consequently, omission, duplication, insertion, substitution, and
permutation cannot preserve a valid certificate.

## Sealed fixture

The verifier used `2 tasks × 2 regimes × 1 embodiment = 4` cells:

```text
(task 100, regime 300, body 500) -> positive
(task 100, regime 400, body 500) -> positive
(task 200, regime 300, body 500) -> positive
(task 200, regime 400, body 500) -> negative
```

The suite is factorially complete even though it is not attained. This separation
is essential: experimental coverage describes what was tested, while attainment
describes what succeeded.

## Abstention and refusal evidence

ABI v165 returns distinct accepted abstentions for unavailable upstream suite
evidence and insufficient certificate capacity. It rejects missing, duplicate,
out-of-design, and reordered cells; malformed or edited axes; edited manifests and
suite certificates; nonzero reserved fields; hidden unused values; and output
aliasing. Repeated evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `168/168` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v165 header SHA-256:
  `964AEF19333D447475785AA4E6EA6DE06A736C836BC805FA8BDF73F2B091BA37`
- machine-readable record:
  `data/round-501-presealed-factorial-benchmark-coverage-audit.json`

## Claim boundary

This round proves exact coverage only relative to one explicitly declared finite
Cartesian product. It does not prove that the selected axes are adequate or
representative, nor does it prove unseen-environment generalization, general
robotics competence, future performance, safety, controller or hardware approval,
policy authority, or execution authority.

Project completion remains false.
