# Round 379: semantic uncertainty interface

## Result

**PASS at the design and independent-oracle level.** A dimension-generic affine-set
contract can represent ABI v43 exactly while negotiating smaller consumer capacities
without silent semantic loss.

## Frozen behavior

- capacity 9 with exact policy: 9/9 states exact;
- capacity 8 with exact policy: 8 exact and the nine-axis witness abstains;
- capacity 4 with outward-box policy: 4 exact and 5 explicitly coarsened;
- every coarsening encloses the original coordinate geometry;
- every discarded semantic ID appears in the receipt;
- no authority field changes.

For a discarded generator set $D$, coordinate-wise replacement radii are

$$
r_j=\operatorname{nextafter}\left(\sum_{i\in D}|g_{ji}|,+\infty\right).
$$

This provides a conservative transport when exact correlation cannot fit, while telling
downstream consumers that temporal and cross-coordinate semantics were lost.

## Key distinction

Capacity is a consumer capability, not a property of the physical world. Nine is the
exact requirement for the current fixture. The interface carries runtime axis counts and
lets each consumer require exactness, accept receipt-backed coarsening, or abstain.

The design is in `docs/rounds/379_semantic_uncertainty_interface_design.md`. Its
independent oracle is `experiments/379_semantic_uncertainty_interface_oracle.py`, with
evidence in `data/round-379-semantic-uncertainty-interface-oracle.json`.

## Claim boundary

This round establishes the contract mathematics and fixture behavior. Native ABI v44,
additional coordinate adapters, optimal reductions, WCET, safety, and deployment remain
unproven.

