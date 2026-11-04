# Round 535 authenticated live provider inference: sealed evidence

Round 535 is sealed.

The preregistration and the fixed-capacity C17 data contract now exist. The contract
binds the ABI v197 tensor, authenticated activation binding, activation manifest,
process request, plugin descriptor identity, live session/request/sequence, and an
explicit per-coordinate action schema. Its result carries the provider proposal and
provider-state digest while every authority and quality field remains explicit.

The public execution function is now connected to a distinct one-request protocol; it
does not wrap ABI v190 transcript comparison. It validates the complete tensor,
canonical-action schema, active retained-worker binding, session/request sequence,
provider descriptor, and result before publishing a proposal.

The Linux internal transport is now implemented against an already-open executable
descriptor. It performs `fexecve`, HELLO/READY, one arbitrary INFER/RESULT exchange,
content-identity and SHA-256 validation, SHUTDOWN/BYE, bounded wait or kill, reaping,
and resource accounting. Its harness uses state and memory values absent from the
sealed evaluation transcript and checks the returned values only after inference.

The local WSL distribution could not run because its configured VHDX was missing, so
Linux verification was moved to a local Ubuntu 24.04 container. The Windows path
now passes unknown-input robot and virtual activation, strict malformed/alias
rejection, locked-file execution, finite bounded proposal validation, exact-once
activation consumption, and crash/hang/malformed/replay/oversize/canary containment.
Both platforms now pass the arbitrary-input positive path and crash, hang, malformed,
replay, oversize, and canary containment. Robot and virtual authenticated activation
execute the public ABI on both platforms. Complete suites pass 213/213 on Windows and
214/214 on Linux. Independent installed consumers report ABI v198, and all 197
installed public headers are byte-identical to source on both platforms.

This seals invocation and proposal semantics only. It does not prove that a provider
is trained, accurate, causal, stable, real-time, safe, deployment-ready, or authorized
to command hardware.
