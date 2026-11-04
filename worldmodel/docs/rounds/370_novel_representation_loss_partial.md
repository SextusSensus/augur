# Round 370 interim: exact lineage is stricter than generator-ID reuse

## Status

**ACTIVE.** ABI v40 compiles and independently replays ABI v36, but the complete ten-gate
verifier is not yet sealed.

## Corrected inheritance rule

A reserved generator is inherited only when a predecessor with the same lineage exists
and exact Taylor propagation maps its coefficient to the current coefficient:

$$
(g_Q,g_J)\mapsto(g_Q+w g_J,g_J).
$$

The current generator must also be a pure nonnegative axis before subtraction from ABI
v34's discarded radius. Same-ID creation, slack enlargement, or coefficient transformation
is novel loss. Identity reductions do not subtract any axis because ABI v34 discarded
nothing.

## Current evidence

With no inherited remainder, ABI v40 exactly reproduces ABI v36's original maximum of
$1.501375001991784\times10^{-8}$. On the nine-cell ABI v38 refined mesh, no reserved axis
has an exact predecessor witness. ABI v40 therefore subtracts zero and exactly reproduces
ABI v36's refined maximum of $2.0020937586836282\times10^{-8}$.

A positive two-lineage fixture now supplies an exact shared $10^{-12}$ pure Q-axis
generator across four cells per lineage. ABI v40 charges $10^{-12}$ as novel at each
order-zero origin, then reports `inherited_q=10^{-12}` in every downstream cell and
subtracts precisely that amount from the local ABI v34 discarded Q radius. All other
discarded Q/J radii remain novel. ABI34, ABI35, and ABI36 certificates are rebuilt after
the fixture modification, so this result is not obtained by editing certificate bytes.

An earlier prototype subtracted any pure reserved axis found in the current source set and
reported $2.001843750609843\times10^{-8}$. That rule was rejected because generator-ID
reuse did not prove inherited uncertainty and could underestimate new loss. The stricter
implementation removes that unsound classification.

## Consequence

The canonical regression is not primarily an accounting artifact. The added boundary
really creates or reshapes axis-box uncertainty. Monotone progress therefore requires a
representation that transports shared correlated generators across refinement, not only
a different counter.
