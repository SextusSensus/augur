# Round 448 result: previous-command proposal provenance

## Result

PASS. ABI v112 joins the timestamped previous-command state to an earlier ABI v107
proposal, the ABI v110 replay that consumed the state, and the ABI v111 exact-time
receipt that audited the replay. It requires exact equality of candidate, target
embodiment, action space, axes, units, values, context, state, clock, and timestamp
lineage for a verified chain.

## Verified gates

- exact full-content identities for all four supplied receipts;
- previous command axes, units, and values equal the earlier proposal exactly;
- verified chains require the earlier and current candidate identifiers to agree;
- the replay's previous-state identity and ABI v111's replay identity join exactly;
- current physical infeasibility remains an abstention while retaining earlier-proposal
  provenance; upstream proposal abstention remains structurally empty;
- atomic rejection of stale hashes, mixed candidates, bodies, action spaces, contexts,
  states, clocks, times, channel shapes, axes, units, values, malformed parents,
  reserved data, and aliases;
- deterministic C17 ABI v112, package 1.12.0 metadata, and 115/115 native tests.

## Physical boundary

The receipt proves that a declared previous command equals an earlier model proposal.
It does not prove that software transmitted the command, hardware accepted it, an
actuator attempted it, or the physical system achieved it. Corresponding summary fields
remain false, along with controller, runtime, hardware, execution, policy, and safety
authority.

Evidence: `data/round-448-previous-command-provenance.json`.

