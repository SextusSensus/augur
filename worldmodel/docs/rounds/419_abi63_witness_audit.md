# Round 419 ABI v63 witness-sufficiency audit

## Finding

The nonlinear residual-tube certificate is not self-sufficient for canonical
verification. It retains the four declared domain radii and the final maximum tube
radii, but omits the fifteen residual components supplied per active channel:

- nonlinear, linearization, discretization, saturation, and contact position radii;
- the corresponding five rate radii;
- the corresponding five generalized-force radii.

The closed-loop child contains the controller matrix and base disturbance radii, but it
cannot recover these residual terms. Consequently, the current receipt cannot reproduce
the five-term outward-rounded residual sums or the augmented recurrence.

## Required correction before ABI v83

Retain the presence mask and contact-mode membership plus every active residual component
in canonical child-channel order. Inactive slots must be exactly zero. The logical
validator must prove residual input-order independence, while regression evidence must
show that changing any source family changes the receipt and its recomputed maxima.

This correction preserves the existing five-source additive model and proposal-only
authority boundary; it does not validate how residual evidence was obtained.

