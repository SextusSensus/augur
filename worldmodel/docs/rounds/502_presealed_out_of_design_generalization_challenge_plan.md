# Round 502 preregistration: presealed out-of-design generalization challenge

## Objective

Measure finite evidence on physical conditions deliberately excluded from the ABI
v165 factorial benchmark design. This begins testing whether the reasoning system
transfers beyond familiar task-regime-embodiment cells without converting a finite
held-out result into a claim of universal environmental understanding.

## Scientific object

Let `F_train` be the sealed factorial benchmark cells and let `H` be a separately
sealed challenge set. Require

```text
H != empty,
H intersection F_train = empty.
```

Each challenge must declare which axes are held out:

```text
task novelty | physical-regime novelty | embodiment novelty | composed novelty.
```

For every challenge endpoint, preserve its preregistered acceptance boundary and
observed positive or negative result. Define only the finite empirical statistic

```text
held_out_attainment = AND(endpoint_positive for endpoint in H).
```

This is not an estimator of performance over all possible environments.

## Required ABI resolution

ABI v166 will consume content-bound ABI v165 design/coverage evidence and a
presealed, canonically ordered held-out challenge manifest. Each challenge binds a
unique ID, task, physical regime, embodiment, novelty mask, upstream acceptance
certificate/summary identities, provenance, and seal.

## Preregistered gates

1. bind the complete ABI v165 design, certificate, and summary plus the complete
   held-out challenge manifest and upstream endpoint evidence;
2. require every held-out tuple to be absent from the factorial product;
3. require each declared novelty bit to match the actual axis membership relation;
4. require at least one novel axis per endpoint and reject false novelty labels;
5. require unique endpoint IDs, tuples, upstream identities, and canonical order;
6. preserve positive and negative challenge results without deletion or replacement;
7. distinguish challenge-set unavailability from output-capacity insufficiency;
8. reject leakage, overlap, duplicates, omissions, reorderings, post-seal edits,
   hidden fields, identity mismatch, and output aliases;
9. prove deterministic output and expose an exact failure-index set;
10. deny distribution-wide generalization, representativeness, environmental
    sufficiency, general robotics competence, safety, and execution authority.

## Planned fixtures

Use the Round 501 `2 × 2 × 1` factorial design plus four held-out challenges: one
novel task, one novel physical regime, one novel embodiment, and one composed-novel
tuple. Include at least one valid negative result. An in-design tuple mislabeled as
held out, an incorrect novelty mask, or reuse of training/evaluation evidence must
be rejected.

## Claim boundary

Passing will prove only that a finite, predeclared, disjoint challenge set was
evaluated without benchmark leakage and that its results were preserved. It will
not prove effortless understanding of arbitrary environments, open-world
generalization, safe deployment, or competence on an unbounded population.
