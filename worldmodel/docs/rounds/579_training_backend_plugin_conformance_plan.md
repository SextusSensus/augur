# Round 579 training-backend plug-in conformance: plan

Status: preregistered

## Product gap

Rounds 577-578 define jobs and durable worker state, but a company still has no stable
contract for attaching its preferred trainer or compute environment. Directly baking
PyTorch, JAX, a cluster scheduler, or a vendor service into the worker would couple
the scientific job to one infrastructure choice.

## Objective

Define and implement an immutable backend manifest plus process-isolated `describe`
handshake. Bind a conformant backend to an exact compiled job only when recipe,
compute-profile, phase, checkpoint, resume, metric, and authority declarations agree.
The reference process describes capabilities only and must reject execution.

## Preregistered gates

- Backend manifest binds ID/version, transport, protocol, executable bytes, supported
  recipe/version pairs, compute profiles, phases, checkpoint format, resume support,
  metric schema, timeout, and resource limits.
- Executable SHA-256 is verified before launch; launch uses an argument vector without
  a shell and a bounded timeout.
- `describe` returns exactly one JSON object whose backend/protocol/capabilities match
  the immutable manifest and whose authority flags are all false.
- The same backend package conforms for both Round 577 recipe families and produces
  distinct immutable job bindings.
- Binding validates the complete compiled-job manifest and selected compute profile,
  then exports resolved binding, conformance report, status, and hash manifest
  atomically.
- Relocated equivalent inputs produce identical binding IDs and scientific artifacts.
- Wrong executable/manifest/job hash, unsupported recipe/profile/phase, missing resume
  or checkpoint capability, handshake identity/capability mismatch, malformed output,
  nonzero exit, timeout, extra output, unsafe path, existing output, and unknown fields
  fail before a binding is published.
- No `execute`, `fit`, or model-training operation is invoked. Training and all
  evaluation/deployment authority remain false.

## Claim boundary

Passing proves a backend discovery/conformance/binding mechanism, not framework
integration, optimizer execution, useful checkpoints, remote security, scheduler
reliability, trained performance, simulation eligibility, or deployment readiness.
