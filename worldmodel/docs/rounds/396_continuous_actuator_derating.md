# Round 396: continuous actuator derating envelope

## Result

**PASS.** ABI v60 intersects ABI v59 generalized-force demand with conservative continuous
actuator capacity derived from bounded electrical, thermal, supply, and transmission data.

## Evidence

- capacity uses minimum motor constant, transmission ratio, efficiency, and thermal
  factor, plus minimum supply headroom and maximum resistance;
- continuous current is bounded by both its declared upper limit and voltage/back-EMF
  headroom before thermal derating;
- zero voltage headroom yields exactly zero physical capacity and explicit abstention;
- strong thermal derating or insufficient supply capacity abstains with no candidate;
- actuator-record permutation produces a byte-identical channel-ordered receipt;
- all electrical, thermal, supply, and transmission presence bits are mandatory;
- missing/duplicate channel or actuator identities, malformed/nonfinite ranges, invalid
  efficiency/resistance/thermal domains, and state mismatch fail atomically;
- upstream dynamic abstention propagates without reading actuator records;
- no device call, driver message, hardware approval, or execution authority;
- package 0.60 advertises ABI v60; native/C17 suite passes 63/63.

Implementation: `native/worldmodel_continuous_actuator_derating.cpp`. Verifier:
`experiments/396_continuous_actuator_derating_harness.py`. Machine receipt:
`data/round-396-continuous-actuator-derating.json`.

## Numerical and physical disclosure

All positive capacity factors are rounded downward and clamped to their physical
nonnegative domain. Capacity is symmetric in output-force sign; this assumes the supplied
bounds apply equally to motoring and regenerative directions. The model is continuous
steady-state capacity and does not grant peak-current or transient thermal credit.

## Claim boundary

ABI v60 trusts actuator and thermal bounds. It does not model controller saturation,
asymmetric regeneration, battery dynamics beyond supply headroom, transient peak capacity,
thermal evolution during the envelope, device health, hardware approval, command
delivery, or execution authorization.

