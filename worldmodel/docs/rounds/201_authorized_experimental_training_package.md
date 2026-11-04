# Round 201 - Authorized Experimental Training Package

The package binds eleven actual code, dataset, and evidence artifacts plus a
frozen recipe. It specifies three deterministic seeds, replay-balanced old and
novel sampling, zero interface training, bounded single-GPU resources, a safe
checkpoint format, and three mandatory post-training audits.

Builder, authorizer, and operator are distinct. Authorization permits an
external operator to initiate only the experiment. A compatible dry run verifies
all hashes, resource availability, an empty output intent, and offline operation.
Insufficient memory, network dependence, escaped paths, extra roles, content
tampering, and self-authorization fail closed.

Training remains disabled by default. The dry run generates no command and
records zero training calls, runtime authority, or hardware approval.
