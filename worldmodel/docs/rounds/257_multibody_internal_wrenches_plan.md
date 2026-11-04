# Round 257 Plan: Multi-Body Internal Wrench Pairs

Round 256 advances one free body. This round preregisters atomic composition of
several such bodies under pairwise internal impulses that obey Newton's third law.

For interaction `(a,b,c,P)`, apply world linear impulses `P` and `-P`. With body
positions `p_i` and rotations `R_i`, apply body angular impulses

`L_a=R_a^T ((c-p_a) x P)`,

`L_b=R_b^T ((c-p_b) x (-P))`.

Then total internal linear impulse is zero, and total torque about the world
origin is

`p_a x P + R_a L_a + p_b x (-P) + R_b L_b = c x P-c x P=0`.

Accumulate every pair, then advance every body with Round 256 using zero external
wrench. The transition is atomic: if any child abstains, expose no next body
population. Record per-body impulses, pairwise cancellation, total internal
wrench, and summed discrete work.

Preregister exact internal wrench cancellation, total linear-momentum
conservation, central-impulse angular reduction, isolated Round 256 reduction,
pair orientation reversal, body/contact permutation equivariance, point shift
along the impulse, summed child energy-work identity, replay/nonmutation, invalid
interaction and child-budget refusal, provenance, and nongranting authority. The
interactions are supplied evidence; this round does not solve joint constraints
or discover collision impulses.
