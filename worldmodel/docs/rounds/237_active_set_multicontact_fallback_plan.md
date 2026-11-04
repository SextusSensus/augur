# Round 237 Plan: Active-Set Multi-Contact Fallback

For `c` planar contacts, enumerate the finite mode set
`{separate, stick, positive-slip, negative-slip}^c`. Each assignment produces a
`2c x 2c` linear system for impulse `lambda`; retain only solutions satisfying
normal complementarity, friction bounds, and the mode's tangential velocity sign.
For multiple feasible candidates, select minimum contact objective
`0.5 lambda^T A lambda - d^T lambda`, as in the Round 229 reference.

Enumeration is independent of projected iteration but exponential. Freeze a mode
budget and return no impulse when `4^c` exceeds it. A dispatcher first uses Round
236 consecutive-solution certification, then invokes active sets only after that
path abstains. Every accepted fallback reports its route, modes evaluated,
feasibility residual, and work separately.

Replay the Round 236 mode population and deliberately coarse recovery population.
Require complete support through three contacts, agreement with tightly converged
projected solutions, actual fallback activation, complementarity/passivity,
reflection and permutation equivariance, deterministic mode choice, exact mode
accounting, over-budget and infeasible no-state refusal, invalid-input refusal,
and nongranting outputs.

This is a bounded small-system fallback. It does not make exponential enumeration
scalable, certify continuous uncertainty boxes, prove exact floating-point error,
cover rigid redundant contacts, or authorize hardware execution.
