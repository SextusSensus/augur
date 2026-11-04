# Round 501 preregistration: presealed factorial benchmark-coverage audit

## Objective

Verify that an ABI v164 endpoint suite covers every cell of a declared finite
task × physical-regime × embodiment benchmark design exactly once. This prevents a
small or convenient endpoint collection from being described as broad robotics
coverage merely because every included endpoint passed.

## Scientific object

For sealed axis sets

```text
T = {task_0,...,task_(t-1)}
R = {regime_0,...,regime_(r-1)}
B = {body_0,...,body_(b-1)},
```

the required factorial cell set is

```text
F = T × R × B,
|F| = t * r * b.
```

Every ABI v164 manifest endpoint must map to one unique cell in `F`, and every cell
must appear exactly once. Factorial completeness is independent of endpoint pass or
failure: a complete mixed-result suite is still factorially complete.

## Required ABI resolution

ABI v165 will consume a presealed factorial design containing canonical ordered
task, regime, and embodiment identity arrays, together with content-bound ABI v164
manifest/certificate/summary objects. It will construct the expected Cartesian
product deterministically and compare it with the suite endpoints.

## Preregistered gates

1. content-bind all three complete axis sets, their roles, the ABI v164 manifest,
   certificate and summary, design identity, provenance, and seal;
2. require nonempty, unique, strictly ordered nonzero identities on every axis;
3. compute the exact Cartesian-product cell count with checked integer arithmetic;
4. require the suite endpoint count to equal the expected cell count;
5. require every suite `(task, regime, embodiment)` tuple to occur in the declared
   product exactly once;
6. preserve endpoint result and failure status while separating factorial
   completeness from suite attainment;
7. reject missing, duplicate, additional, out-of-design, reordered, or substituted
   cells and edited upstream objects;
8. return distinct accepted abstentions for unavailable suite evidence and product
   capacity insufficiency;
9. reject identity mismatch, hidden fields, overflow, and aliases, and prove byte
   determinism;
10. deny real-world representativeness, adequacy of the chosen axes, unbounded
    environment coverage, general robotics competence, future performance, safety,
    hardware, controller, policy, and execution authority.

## Planned fixtures

Use `2 tasks × 2 regimes × 1 embodiment = 4` required cells. The complete fixture
must preserve all four cells regardless of their positive/negative results. Missing
one cell, duplicating one tuple, inserting an undeclared regime, permuting canonical
order, or changing an upstream manifest after sealing must be rejected.

## Claim boundary

Passing will prove completeness only relative to the explicitly declared finite
axes. It will not establish that those axes are representative or sufficient for
real robots, unseen environments, new embodiments, deployment, or physical action.
