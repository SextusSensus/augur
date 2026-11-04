# Round 140: Low-Friction Noninteraction Source Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-140-low-friction-noninteraction-source-audit.json`

Round 140 acquires 4,320 fresh source-only cases at friction `{0.15,0.25}` over
all six solver settings, twelve geometries, two reflected velocity signs, and
fifteen programs. Two independent physical regenerations are byte-identical at
SHA-256 `da9049fae53c8c5b5fd2f19e4e38717796c208ce7f208b21385c00e8a78309aa`.
Every initialization is acknowledged.

The preregistered reachability certificate compares maximum planned forward
prefix displacement with the initial gap. It certifies 432 noninteraction rows,
has `1.0` precision, and recalls `75%` of all realized no-contact rows. Its
decisions, margins, and point inputs are exactly reflection invariant. Every
certified target impulse is exactly `0.0 N s`.

The frozen point model violates that physical invariant. It predicts positive
impulse in `95.83%` of certified cases, with mean `0.06067 N s`. Only `31.94%`
of the bounded impulse intervals contain the true zero, producing 294 certified
misses. Because certified support distance is low (`2.68186` mean), this is a
mean-structure error rather than out-of-support uncertainty.

Low-friction contact evidence also remains insufficient. Possible-contact
minimum coverage is `0.85016`; cone-off solver coverage is `0.65694`, versus
`0.90278` for cone-on. Therefore the next repair has two separately justified
parts: compose exact zero impulse into the point/interval contract only for
certified noninteraction, and retrain contact uncertainty using new
low-friction source rows. Round 141 must evaluate both against newly generated
sealed low-friction interpolation values that have not selected either repair.

