# Round 587 self-contained user training launch: plan

Status: preregistered

## Objective

Package fit-only rows, exact trainer mathematics, initialized SafeTensors, source
lineage, resource/seeding controls, and a real PyTorch fit entrypoint so a user can
later train without editing code or mathematics. Build both learned and hybrid
bundles. Require an explicit runtime confirmation before any training operation.

## Verification boundary

Preflight must reconstruct the real module, load every tensor, validate every fit row
and role, and prove cross-artifact job/spec/binding/envelope lineage. Relocation must
be deterministic. Cross-job substitution, non-train leakage, tensor/spec/hash/status,
unsafe path, existing output, and missing/wrong confirmation must fail closed.

Tests invoke only bundle construction, preflight, and confirmation refusal. They read
no rows into a model and perform no forward, backward, or optimizer step. Passing
does not prove training, performance, evaluation, export, or deployment.
