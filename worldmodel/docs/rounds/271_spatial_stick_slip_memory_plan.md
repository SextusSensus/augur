# Round 271 Plan: Spatial Stick-Slip Memory

Round 270 accepts an instantaneous staged 3D friction solve. Round 271 adds a
nongranting temporal memory layer; it does not reinterpret impact impulse as a
persistent force.

For each stable contact identity, store phase, regime, age, prior unit normal,
tangent displacement, cumulative slip distance, and transition event. Recover
post-friction tangent velocity in the solver's two-coordinate basis as

`v_t^+=g+W x`,

then map it to world coordinates. Classify an active contact as stick when tangent
speed is below `stick_enter_speed` and cone slack exceeds `cone_enter_margin`.
An existing stick remains stick until speed exceeds the larger
`stick_exit_speed` or cone feasibility is lost. Zero normal impulse separates;
zero friction is a distinct active regime.

Between observations, parallel-transport the stored tangent displacement by the
minimum rotation taking the previous normal to the current normal, then add
`dt v_t^+`. Antipodal normals are ambiguous and must abstain rather than select an
arbitrary transport axis. Separation clears tangent displacement; re-entry starts
with zero transported history. Cumulative slip distance increases only in slip.

Preregister exact tangent transport and norm preservation; stick/slip/zero-
friction/separation boundaries; noisy speed hysteresis without chatter; slip
reversal and cumulative distance; release/re-entry reset; contact permutation;
deterministic sequence composition; composition with 300 Round 270 outputs with
observed stick and slip; malformed state, unstable identity, antipodal-normal and
solver-abstention refusal; time/age accounting; and nongranting authority with no
new impulse or command.

This round does not feed memory back into force/impulse optimization, model
compliance, solve persistent normal loads, discover contact identity, authorize
hardware, or execute control.
