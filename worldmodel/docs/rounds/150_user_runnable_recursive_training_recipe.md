# Round 150: User-Runnable Recursive Training Recipe Infrastructure

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Outcome

Round 150 implements a resolve-only path for preparing recursive physical-model
training without fitting weights. A strict project selects one versioned recipe,
five immutable input artifacts, a compute profile, multiple random seeds, and a
non-overwriting export location. The resolver verifies source lineage, accepted
Round 149 evidence, Round 145 fit/calibration roles, and unopened future
mechanisms before emitting a safe JSON plan package.

The canonical resolved run is `5ab18327c029d46f`. Its status is explicitly:

```text
resolved=true, validated=true, trained=false, evaluated=false,
simulation_eligible=false, hardware_approved=false
```

Two fresh relocated projects produce byte-identical packages and the same run
identity. The package contains a resolved plan, validation report, status, and
cryptographic artifact manifest.

## Refusal evidence

The Gauntlet rejects:

- unknown project fields and arbitrary recipe identifiers,
- any execution action other than `resolve-only`,
- duplicate or invalid seeds,
- overwrite requests and output escape,
- missing inputs or SHA-256 mismatch,
- mutation of the disjoint fit/calibration role assignment,
- opened-transfer leakage even when the altered evidence file is supplied with
  its own matching new hash.

Static and behavioral checks confirm that the resolver imports and invokes no
fitter or training engine.

## Accepted boundary

Accepted claim: deterministic leakage-safe resolve-only recursive training
infrastructure.

Not claimed: a trained recursive model, scientific repair of Round 148,
simulation eligibility, hardware approval, a graphical interface, or an
independent-human self-service result.

## Next infrastructure step

Generalize the canonical-data and embodiment onboarding boundary so an adopter
can map its own compatible structured trajectories and controller interface to
this recipe. Validate semantics and generate a dry-run coverage/compute report
without training. Full fitting remains an optional downstream operation.

