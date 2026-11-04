# Round 399: nonlinear residual augmentation

## Result

**PASS.** ABI v63 augments the ABI v62 finite-horizon recurrence with explicit nonlinear,
linearization, discretization, saturation, and contact-mode residual radii at every step.

## Evidence

- all five residual-source presence bits are mandatory;
- the augmented position/rate/force tube is measurably larger than the linear-only tube;
- residual domains must contain initial and every propagated error radius;
- the declared input domain must contain ABI v58 required-rate magnitude;
- residual-domain or physical-margin escape yields abstention with no candidate;
- controller-axis and residual-record permutations produce a byte-identical receipt;
- missing/duplicate/unknown channels, incomplete sources, contact-mode mismatch,
  negative/nonfinite radii, and stale state identity fail atomically;
- upstream closed-loop abstention propagates without reading residual records;
- no hardware approval, command delivery, device I/O, or execution authority;
- package 0.63 advertises ABI v63; native/C17 suite passes 66/66.

Implementation: `native/worldmodel_nonlinear_residual_tube.cpp`. Verifier:
`experiments/399_nonlinear_residual_tube_harness.py`. Machine receipt:
`data/round-399-nonlinear-residual-tube.json`.

## Model disclosure

Residual radii are constant over the finite horizon and are summed by source with outward
rounding. The certificate is local to declared position/rate/force/input domains and one
contact mode. ABI v63 replays the step recurrence because final maxima alone cannot prove
that every intermediate step stayed inside the residual-validity domain.

## Claim boundary

ABI v63 trusts residual enclosures and source completeness. It does not prove their truth,
cover contact-mode transitions, establish global nonlinear stability, verify controller
implementation, approve hardware, deliver commands, or authorize execution.

