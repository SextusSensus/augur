# Round 201 - Authorized Experimental Training Package Plan

## Objective

Turn the accepted but unapplied Round 198-200 chain into a reproducible package
that an external operator can train without changing mathematical code. Package
resolution and dry-run validation must not start training.

## Immutable package

Bind the actual known and novelty context datasets, sealed integration
evaluation, old-retention set, interface probes, reference selection, novelty
report, integration proposal/evaluation, interface audit, training entrypoint,
and recipe by relative path, bytes, and SHA-256. Freeze:

- model entrypoint and safe checkpoint format;
- optimizer, learning rate, weight decay, epochs, and batch size;
- three unique seeds and deterministic algorithms;
- old/novel replay ratio and zero interface-training fraction;
- compute-time and memory ceilings;
- mandatory sealed integration, forgetting/interface, and rollback audits;
- default-disabled training and no network requirement.

## Authorization lifecycle

The package builder and experimental-training authorizer must be distinct. An
authorization permits only explicit operator-initiated experimental training; it
does not execute a command or confer simulation, hardware, deployment, or model
activation authority. The operator remains a third distinct role.

## Dry run

Rehash every artifact, verify environment compatibility and empty output intent,
and emit a deterministic readiness report. The dry run must record zero training
calls and no generated command. Missing, changed, escaped, or extra artifacts,
self-authorization, insufficient resources, and network-dependent environments
must fail closed.
