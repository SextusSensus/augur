# Round 379 preregistration: semantic uncertainty interface

## Objective

Define a general downstream contract that consumes exact correlated uncertainty axes
without hard-coding nine as a universal physical constant or forcing every consumer to
understand ABI v42 merge history.

## Proposed abstraction

Each bounded state exposes a center, typed physical coordinates, and a fixed-capacity list
of semantic axes

$$
x=\bar x+G\xi,\qquad \xi_i\in[-1,1],
$$

where every column of $G$ has a stable semantic ID. A separate receipt records any
conservative coarsening. Consumers declare the maximum capacity they accept and must
either preserve axes exactly, emit a certified coarsening receipt, or abstain.

## Gates

1. ABI v43 maps losslessly into the generic contract;
2. coordinate dimensions, units, frames, time, sensor, contact, and provenance bind;
3. semantic IDs remain stable through declared linear dynamics;
4. capacity negotiation never silently drops or merges an axis;
5. coarsening preserves geometry and explicitly reports semantic loss;
6. exact and coarsened consumers cannot confuse their authority levels;
7. ABI v43's nine-axis fixture is supported without making nine universal;
8. malformed dimensions, duplicate IDs, nonfinite values, capacity, and alias failures
   are atomic;
9. storage order does not change canonical content;
10. deterministic replay, allocation policy, packaging, C17, and non-granting authority.

## Decision rule

Pass only if one interface can represent ABI v43 exactly and can also fail closed or
coarsen transparently when a consumer has less capacity. A larger array alone is not a
general semantic interface.

