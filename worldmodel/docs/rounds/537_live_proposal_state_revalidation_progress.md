# Round 537 live proposal state revalidation: sealed evidence

Round 537 is sealed.

ABI v200 reconstructs the exact lineage from an ABI v199 body-coordinate proposal to
its ABI v198 inference, ABI v197 tensor, and source ABI v196 physical state. A new ABI
v196 state is compared under a content-addressed validity policy containing a maximum
age, unique typed critical channels, endpoint-drift tolerances, and an optional
direct-observation requirement.

For each critical channel, the implementation matches entity kind, entity ID,
quantity, component, and unit. It evaluates the maximum absolute change in lower and
upper interval endpoints and accepts equality at the declared tolerance. Policy order
does not define channel correspondence.

Robot and virtual cases pass. Zero-age, positive-age, boundary equality, policy
permutation, and explicitly permitted persistence pass. Staleness, drift, missing
channels, forbidden persistence, and embodiment or clock mismatch abstain distinctly.
All upstream substitutions, reversed ticks, duplicate declarations, unit mismatch,
nonfinite values, capacity, trailing data, malformed input, and aliasing are covered.

Complete suites pass 217/217 on Windows and 218/218 on Ubuntu 24.04 Linux. Independent
installed C consumers report ABI v200; all 199 installed public headers match source
on both platforms. Revalidation establishes applicability only within the declared
state envelope. It grants no safety, controller, hardware, deployment, or execution
authority.
