# Round 418 ABI v62 witness-sufficiency audit

## Finding

The current closed-loop error-tube certificate is not self-sufficient for canonical
verification. It retains derived maximum position/rate/force radii, margins, and one
global contraction bound, but it omits the controller interval matrix and each axis's
initial and additive disturbance radii. Those values are necessary to recompute the
induced infinity norm and every finite-horizon recurrence.

The child energy certificate supplies the physical margins and identity chain, but cannot
recover controller evidence that was supplied only through `wm_closed_loop_error_axis`.
Canonicalizing the current receipt would therefore authenticate derived claims without
their mathematical witnesses.

## Required correction before ABI v82

Retain, for every active channel:

- the full active `matrix_lower` and `matrix_upper` row in canonical channel order;
- initial position, rate, and generalized-force radii;
- additive position, rate, and generalized-force disturbance radii.

Inactive matrix elements and inactive channel slots must remain exactly zero. The logical
validator must emit channel-order-independent receipts. A focused regression must prove
that matrix and radius changes alter the receipt, malformed inactive data rejects
atomically, and all prior ABI v62 behavior remains intact before canonicalization begins.

## Scope

This is a representation-sufficiency correction. It does not change the declared
discrete error recurrence, turn proposals into control commands, or grant runtime,
hardware, safety, or execution authority.

