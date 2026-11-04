# Round 416 dependency audit: ABI v60 actuator witnesses

## Finding and correction

ABI v60 originally retained derived current and force capacity but omitted the eight
electrothermal interval pairs used to compute them. The receipt now retains motor constant,
continuous current, transmission, efficiency, supply voltage, absolute back-EMF,
resistance and thermal-factor intervals per active actuator.

The physical computation is unchanged. The strengthened receipt allows an independent
canonical resolver to reproduce every clipping and downward-rounding step and distinguish
different physical witnesses that happen to yield the same capacity.

## Compatibility boundary

All downstream by-value embeddings must rebuild. Pre-correction development receipts are
not sufficient for canonicalization and no stable external binary or hardware interface is
claimed for them. Canonical ABI v80 is assigned only after the corrected dependency suite
and focused ABI v60 physics verifier pass.
