# Round 289 preregistration: observed temporal world

## Composition

Maintain one state containing the Round 288 structured contact tracker and the
Round 287 temporal physical world. For each noisy detection frame:

1. infer persistent contact identities and filtered geometry;
2. reject any association ambiguity or uncertainty above explicit limits;
3. assign caller-supplied material stiffness and friction;
4. perform the certified temporal transition;
5. commit tracker and physical world together only if every stage accepts.

No contact material is inferred from noisy geometry. An empty unambiguous frame
is a valid contact-free observation and may advance free dynamics. Ambiguity,
excess uncertainty, or physical refusal returns no next observed world.

## Falsifiers

Identity instability, order/frame dependence, passivity failure, hidden
uncertainty, partial tracker advancement after physics failure, partial physics
advancement after tracking refusal, or any granted execution authority
falsifies acceptance.
