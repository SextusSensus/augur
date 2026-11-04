# Round 232 Plan: Observation and System Identification

Replace exact kinematic and mechanism inputs with two validated interfaces.

Kinematic estimator: consume at least five strictly increasing timestamps, noisy
planar body positions, and noisy signed contact gaps. Fit each position coordinate
by ordinary least squares against time; the slope is current velocity. Use the
latest measured gap as gap state. Given declared componentwise observation bound
`epsilon`, report deterministic velocity half-width
`epsilon sum|t_i-t_bar| / sum(t_i-t_bar)^2` and gap half-width `epsilon`.
Unknown/nonfinite/nonmonotone times or bounds fail closed.

Active mechanism estimator: use disjoint controlled probe rows:

- free probe `a_x=F_x/m`, identifying inverse mass by least squares through zero;
- grounded sliding probe `a_x=(F_x-mu m g sign(v_x))/m`.

Fit mass from free rows only, then friction from sliding residuals. Require force
excitation, both sliding directions, positive mass, `0<=mu<=1.5`, and bounded
normalized residuals. Report row counts, excitation, residuals, and nongranting
validity; idle or one-direction probes must abstain.

Preregister noiseless exactness; deterministic bounded-noise containment; disjoint
mass/friction recovery across 300 mechanisms; monotonic/intervention consistency;
idle and shuffled-force ablations; reflection invariance; estimator replay;
one-step persistent-transition improvement over a zero-velocity/default-mechanism
baseline on supported cases; invalid/underexcited refusal; no execution authority.

The experiment uses synthetic analytical observations with a declared noise bound
and known probe forces. It does not establish camera/tactile perception, unknown
noise calibration, real sensor synchronization, online exploration safety,
arbitrary mechanisms, closed-loop control, hardware, or deployment authority.
