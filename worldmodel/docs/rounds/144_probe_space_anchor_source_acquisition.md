# Round 144: Probe-Space Anchor Source Acquisition

Date: 2026-08-09  
Result: **accepted dataset; 7/7 gates passed**  
Evidence: `data/round-144-probe-space-anchor-source-acquisition.json`  
Evidence SHA-256: `97292c6c9c1224d3817b2aff1ed48428b9ed68905482c62441812a08c354b980`

Round 144 materializes the cone-specific anchor design accepted in Round 143.
The source population contains 17,280 depth-ten programs across 48 authorized
iteration/cone/friction groups, 15 reflection-closed programs, 12 geometries,
and two velocity signs. Unlike earlier terminal-only populations, every row
retains its initialization request and complete dimensioned transition trace,
for a total of 172,800 physical transitions. All 17,280 effective simulator
initializations are acknowledged; 14,976 programs realize contact.

Two independent six-worker materializations are byte-identical. The 114.6 MB
population SHA-256 is
`39d54f9190c06cefa5ad2b22dcdd53b47c4d1d83f143603a7116e710ed611ce7`;
the permanent reproduction-proof SHA-256 is
`8af917d152122a488b8f5ea82529f41341aae6e3c2c110d4e6d4b8c432cb4602`.
Reserved off-grid frictions `{0.1775,0.2075,0.2275}` are absent, and every
source row remains role-unassigned.

Reflection pairing, initial states, and action vectors are structurally exact
for all 8,640 pairs. Realized dynamics are not reflection-exact: 6,231 paired
step contacts differ, maximum terminal target error is `0.97180`, maximum trace
state error is `1.33539`, and maximum step-impulse error is `0.30513 N s`.
These observations are retained as physical evidence and are not acquisition
gate failures; a learned model must represent or conservatively bound them.

The accepted authority is an immutable, reproduced source dataset only. No
model was fit or selected, and no planning, control, sealed-validation, or
hardware claim follows from this round.

