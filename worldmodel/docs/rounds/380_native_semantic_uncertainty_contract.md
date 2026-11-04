# Round 380: native semantic uncertainty contract

## Result

**PASS.** ABI v44 implements capacity-negotiated exact, abstained, and receipt-backed
outward-box semantic uncertainty over a dimension-generic affine transport structure.
The initial adapter maps ABI v43 Q/J states.

## Verified behavior

- exact policy, capacity 9: 9 exact, 0 coarsened, 0 abstained;
- exact policy, capacity 8: 8 exact, 0 coarsened, 1 abstained;
- box policy, capacity 4: 4 exact, 5 coarsened, 0 abstained;
- every coarsened output radius is at least its input radius;
- every discarded semantic ID appears exactly once in its receipt;
- exact, coarsened, and abstained statuses are mutually exclusive;
- policy, capacity, evidence, certificate, and alias failures are atomic;
- deterministic allocation-free replay and 47/47 native/C17 tests;
- runtime, hardware, and execution authority remain false.

## Defects found during verification

The first implementation placed nested transactional certificates on the Windows thread
stack and overflowed before returning. ABI v44 now uses fixed-size thread-local scratch
certificates. This preserves allocation-free atomic output and isolates concurrent threads
without requiring heap allocation.

The first outward-box implementation rounded the discarded subtotal upward once. For one
state, adding the preserved subtotal to that replacement rounded one ulp below the input
radius. The final implementation advances each replacement outward until the actual
consumer-visible output sum encloses the recorded input radius. No comparison tolerance
was substituted for this correction.

## Evidence

Implementation: `native/worldmodel_semantic_uncertainty.cpp` and
`native/worldmodel_semantic_uncertainty.h`. Verification:
`experiments/380_semantic_uncertainty_harness.py`. Structured receipt:
`data/round-380-semantic-uncertainty.json`.

## Claim boundary

ABI v44 establishes a transport/coarsening contract and one Q/J adapter. It does not prove
optimal reduction, arbitrary adapter correctness, thread-local memory suitability for all
targets, WCET, safety, or deployment readiness.

