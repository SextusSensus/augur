# Round 281: multicontact assistance promotion audit

## Result

**PASS — 10/10 sealed gates. Default promotion accepted.**

Conditional block-regime seeds are now enabled by default for bounded
multicontact joint solves. Callers retain an explicit disable switch. Every seed
still passes through the unchanged global physical and energy certificates.

## Stratified evidence

Twenty-five problems were tested at each contact count from two through five:

| Contacts | Baseline | Assisted |
|---:|---:|---:|
| 2 | 25/25 | 25/25 |
| 3 | 24/25 | 25/25 |
| 4 | 24/25 | 25/25 |
| 5 | 25/25 | 25/25 |

No baseline certification was lost. Maximum joint residual, penetration, and
cone violation were `8.88e-16`, `1.56e-17`, and `1.14e-13`. Positive combined
energy and negative dissipation were zero.

Six- and twelve-sweep policies had no certification disagreement across 20
cases and differed in velocity by at most `4.44e-16`. Twenty nontrivial contact
permutations agreed to `5.95e-14`.

Median paired runtime overhead was `2.47x`; p95 was `4.21x`, below the
preregistered `3x / 6x` promotion limits.

## Boundary

Default does not mean universally complete or real-time. Exact active-mask
enumeration is still exponential and bounded by the mode budget. Large contact
networks require a different scalable method; hardware timing and changing
contact geometry remain unvalidated.
