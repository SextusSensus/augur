# Round 534 progress: canonical provider-state tensor materialization

## Sealed result

ABI v197 closes the typed-state-to-portable-provider input gap. A content-bound schema
selects physical channels by entity kind, entity ID, quantity, component, and unit;
selects nominal, lower, upper, or interval-width statistics; and applies an explicit
finite affine transform. The output is the exact
`wm_offline_inference_provider_input` used by the existing portable provider ABI.

Tensor location is never inferred from snapshot position. Every active slot has its
own explicit tensor index, and both duplicate slots and duplicate selected statistics
are rejected. Memory input is dimension-bound and included in materialization
identity. Unused schema and memory capacity must remain zero.

Only a complete, structurally revalidated ABI v196 ingress may materialize. A valid
but incomplete ingress or unavailable schema channel returns an explicit abstention;
no partial state tensor survives. Invalid identities, non-finite transforms, zero
scale, capacity overflow, malformed trailing records, or aliases fail before outputs
change.

## Verification evidence

- robot and virtual ingress certificates use the same schema mechanics and produce
  identical provider input for identical physical state;
- reversing structured observation order leaves the provider input byte-identical;
- nominal, lower, upper, and interval-width features are all exercised;
- affine offset/scale transformation and two-dimensional recurrent memory input are
  checked exactly;
- unavailable-channel and incomplete-ingress paths abstain;
- duplicate feature, zero scale, nonzero unused field, excess capacity, identity
  mismatch, unused-memory, and alias cases reject with unchanged outputs;
- strict C17 and C++17 builds pass under MSVC and GCC warning-as-error policies;
- the complete Windows suite passes 205/205 and the complete Ubuntu 24.04 suite
  passes 206/206;
- independent install-tree consumers compile, link, run, and report ABI v197 on both
  platforms;
- all 196 installed public headers are byte-identical to source on both platforms.

## Claim boundary

This round proves deterministic state-to-tensor materialization. It does not prove
that a feature schema is sufficient, that its normalization is statistically useful,
that any provider was trained or invoked, or that model outputs are physically
correct, causal, stable, safe, or authorized for execution.
