# Round 417 dependency audit: ABI v61 energy witnesses

## Finding and correction

ABI v61 originally omitted membership conversion, resistance and voltage witnesses. It
also lacked explicit active bus/thermal counts and resource-ID arrays, making aggregate
slots ambiguous outside the producing process. The receipt now retains all membership
witnesses and canonical resource tables with explicit counts.

The energy equations remain unchanged: constant worst-case demand over the ABI v58 duration,
outward-rounded current/electrical/copper-heat bounds, shared-resource aggregation, and no
regenerative credit.

## Compatibility boundary

All downstream by-value embeddings must rebuild. Earlier development receipts are
insufficient for independent canonical verification and are not accepted. Canonical ABI
v81 is assigned only after the strengthened dependency chain and ABI v61 physics harness
pass.
