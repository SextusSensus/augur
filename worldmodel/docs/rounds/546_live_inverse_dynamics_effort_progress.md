# Round 546 live inverse-dynamics effort: sealed evidence

Round 546 is sealed. ABI v209 consumes one exact ABI v208 assembly identity, executes
the sealed ABI v9 recursive Newton-Euler kernel atomically, and publishes dimensioned
per-joint required effort plus every body's transmitted spatial wrench. Revolute
joints publish torque in newton-metres, prismatic joints publish force in newtons, and
fixed joints retain wrench transmission without inventing an effort dimension.

The harness independently checks a prismatic mass under acceleration, gravity, and
external force; a revolute offset-COM gravity equation including `m g l cos(q)`; fixed,
serial, branched, and mixed trees; velocity-product coupling; sibling permutation;
500 generated acceleration/gravity/external-force linearity cases; malformed and
trailing input; substituted lineage; aliasing; and byte determinism.

Windows passes 235/235 and GCC 13.3 on Ubuntu 24.04 passes 236/236. Independent
installed consumers report ABI v209 on both platforms; all 208 installed headers
match source. Header SHA-256 is
`06BEE848FD108E22F81643A2358AA2B6AA8D6368893E8916F6B2BE0FF8F1E61E`.

Declared-model inverse dynamics and required-effort computation are true. Model truth,
parameter identification, uncertainty robustness, actuator feasibility, calibration,
continuous feedback, collision safety, hardware, deployment, and execution remain
false.
