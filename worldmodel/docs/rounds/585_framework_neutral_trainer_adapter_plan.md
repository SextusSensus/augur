# Round 585 framework-neutral trainer adapter: plan

Status: preregistered

## Objective

Compile exact tensor, architecture, composition, loss, optimizer, schedule,
determinism, checkpoint, role, and resource semantics from either supported job.
Require a content-addressed analytic operator for hybrid residual learning. Produce a
framework-neutral contract implementable in PyTorch, JAX, or another trainer without
changing core mathematics.

## Gates and claim boundary

Learned and hybrid jobs must yield distinct deterministic specs. Tensor dimensions,
role routing, finite-loss policy, seeds, early stopping, non-executable checkpoint
format, and false authority must close. Hybrid compilation fails without the exact
analytic provider; learned compilation rejects one. Job/provider substitution,
schema/equation/dimension/resource/path/output/tamper failures close atomically.

No framework is imported, no optimizer step occurs, and no weights or performance
are produced. Passing proves specification compilation only.
