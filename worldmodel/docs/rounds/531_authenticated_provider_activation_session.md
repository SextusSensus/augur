# Round 531: authenticated provider activation session

## Result

**PASS on the tested local Windows configuration.** ABI v195 connects the ABI v194
authenticated provider selection to the existing contained ABI v190 worker process
without accepting a different path, file, provider, task, process request, trust
receipt, or session. The exact executable is opened non-inheritable, hashed from its
retained handle, denied write/delete sharing, and re-observed from that same handle at
finalization. One robot-target and one virtual-target transcript complete through the
same API. All focused gates and **199/199** native tests pass.

## Activation contract

`wm_begin_authenticated_provider_activation` validates the completed signed-catalog
certificate, selected provider tuple, catalog sequence, task, recovery epoch, and an
ABI v190 process request. The canonical executable path must be the canonical path
derived from that request's bundle root and relative worker name. Its byte length,
SHA-256 digest, and content identity must equal both the process launch declaration
and authenticated selected bundle. The retained Windows handle is non-inheritable and
opened with read sharing only.

`wm_finish_authenticated_provider_activation` accepts only the matching activation
token, immutable binding, manifest, process request/certificate/summary, and recovery
epoch. It verifies containment, protocol, transcript reproduction, commit/publication
ordering, replay nonreuse, worker termination/reaping, and unchanged file identity and
digest before closing the retained handle exactly once.

## Adversarial evidence

The focused native integration test rejects same-byte path aliases, wrong digest,
wrong provider, wrong task, stale catalog sequence, non-complete revoked trust receipt,
cross-session reuse, substituted process requests, reserved fields, output aliasing,
and malformed capacities. Invalid calls leave output bytes unchanged. Repeated
identical sessions yield byte-identical certificates and summaries. Trust,
availability, capacity, containment, protocol, recovery, deadline, and provider-result
abstentions are exercised as eight distinct classes.

## Verification

- final evidence: `data/round-531-authenticated-provider-activation-session-construction.json`;
- complete robot and virtual four-message worker transcripts;
- complete native suite: 199/199;
- installed external strict C consumer includes and reports ABI v195;
- package version: 1.95.0;
- source/installed ABI v195 header SHA-256:
  `F65636190985E2B404BC840A60847D415AC529D1565BD79834F4D2DB8672D816`.

## Claim boundary

This proves one bounded offline authenticated selection-to-worker activation path for
the supplied Windows robot and virtual fixtures. It does not prove universal TOCTOU
elimination, malicious-code safety, provider quality, semantic physical correctness,
production availability, hard real-time behavior, deployment approval, safety, or
physical-action execution authority.
