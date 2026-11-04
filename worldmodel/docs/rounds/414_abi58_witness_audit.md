# Round 414 dependency audit: ABI v58 temporal witnesses

## Finding

The preregistered canonical verifier could not be implemented honestly from the original
ABI v58 certificate. Feasibility used initial-rate and terminal-rate intervals, but the
certificate retained only their derived required acceleration. Multiple distinct physical
witnesses could therefore produce the same receipt, and a resolver could not independently
recompute the claim.

## Corrective action

Before assigning canonical ABI v78, the in-development ABI v58 certificate was amended to
retain all four rate endpoints per active channel. The native computation now copies those
validated inputs into its immutable receipt. Downstream native structs embed ABI v58 by
value and therefore rebuild against the corrected layout.

This is an evidence-sufficiency correction, not a new model claim. Round 414 must now
recompute displacement-rate bounds, initial/terminal acceleration deltas, outward rounding,
and final feasibility from the retained witness values.

## Compatibility boundary

Pre-correction binary ABI v58 receipts are not accepted as evidence for canonicalization.
No stable package release or external hardware interface is claimed for those development
artifacts. Logical semantics remain ABI v58; package layout and all dependent tests must be
rebuilt before Round 414 can pass.
