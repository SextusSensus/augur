# Round 369: iterative refinement progress

## Result

**FAIL — the preregistered monotone-progress hypothesis is false for ABI v36.**

ABI v39 successfully implements the proposed bounded transaction, but the canonical
physical fixture cannot satisfy the two central gates. Its first ABI v38 candidate raises
the exact ABI v36 maximum from

$$1.501375001991784\times10^{-8}$$

to

$$2.0020937586836282\times10^{-8}.$$

Consequently the strict rule rejects the candidate, records one attempted and zero
committed steps, retains the original eight cells, terminates as `NO_PROGRESS`, and
publishes no fused output. The round is not relabeled as a pass and its frozen gate is
not weakened.

## Root cause

ABI v36 accumulates every ABI v34 discarded radius at every prefix:

$$E_Q^+=E_Q+wE_J+\Delta_Q,\qquad E_J^+=E_J+\Delta_J.$$

After refinement, a reserved remainder ID may appear again, but exact dynamical audit in
Round 370 showed that the tested axes are created, enlarged, or transformed at the new
boundary rather than inherited unchanged. ABI v34 correctly reports their full radius
because its certificate proves local enclosure. Shortening $w$ reduces transport
exposure, while the extra reduction boundary adds enough genuinely new reported loss to
increase the global bound.

ABI v36 remains conservative. ABI v40 is still required to distinguish exact inherited
lineage in fixtures where it exists, but it does not reduce the canonical refined metric:
both report $2.0020937586836282\times10^{-8}$ after the exact witness rule is applied.

## Parameter evidence

The increase reproduced for 5, 6, and 7 input generators and derivative-risk radii
$10^{-8},10^{-7},10^{-6},10^{-5},10^{-4}$. Four-generator fixtures have zero reduction
loss and no proposal. Eight-generator fixtures reach bounded construction capacity.
Thus the result is structural across the declared test family, not an isolated floating-
point anomaly.

## What ABI v39 established

Although the progress claim failed, the implementation establishes reusable machinery:

- fixed-capacity, pointer-free final meshes and progress traces;
- ID-indexed depth propagation under source permutation;
- atomic candidate commits;
- strict finite before/after comparisons;
- distinct threshold, no-progress, no-proposal, depth, capacity, and step-limit reasons;
- C17/C++17 warning-as-error compilation; and
- permanently false runtime, hardware, and execution authority.

These implementation facts do not rescue the failed scientific claim. ABI v39 remains
an experimental diagnostic layer, not a promoted monotone-refinement capability.

## Claim boundary

Round 369 disproves monotone descent of the ABI v36 maximum under repeated independent
axis-box reduction for the tested family. It does not prove that all refinement schemes
fail, nor that correlation-preserving reduction cannot converge. It establishes no
deployment, real-time, WCET, hardware-safety, or execution claim.
