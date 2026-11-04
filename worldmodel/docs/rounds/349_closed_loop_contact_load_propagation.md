# Round 349: closed-loop contact-load propagation

## Result

Accepted: **PASS, 12/12 sealed gates**. Canonical evidence is
`data/round-349-closed-loop-contact-load-propagation.json`.

## Model and certificate

ABI v19 composes the declared contact and whole-body certificates into one atomic
proposal. ABI v18 advances finite compliant contact; ABI v16 classifies the resulting
mode and enforces dwell before support promotion; ABI v14 maps only those accepted
forces into support wrenches; ABI v9 receives the same forces as body external loads;
and ABI v15 checks inverse dynamics, exact prescribed-contact balance, actuator,
electrical, thermal, and source feasibility. The composition never optimizes a second
support force and rejects caller-supplied untyped external wrenches, so a contact load
has one auditable provenance through the pipeline.

Two transaction classes preserve persistence without weakening downstream safety. A
well-formed determinate contact step that has not yet completed dwell may advance only
ABI v18/v16 state. Full feasibility commits contact, mode, actuator-exposure, thermal,
and source state together. Solver abstention and any downstream failure commit none;
malformed identity, frame, unit, time, topology, capacity, nonfinite, or alias inputs
return before any output is written.

## Sealed evidence

The analytic static fixture produces `98.10000000046905 N` and an exact prescribed-
balance residual of `4.6904e-10`. A pair of `49.05 N` contacts on one body aggregates
into one `98.1 N` ABI-v9 load; reversing contact order preserves contact-ID results.
A global SE(3) coordinate change leaves contact-coordinate forces and body-coordinate
loads invariant while world force and moment rotate by the declared transformation.

The lifecycle witness is sustained support, sustained support, separation, and impact
re-contact (`4, 4, 0, 2`). Dwell first advances only contact state, then promotes a
fully feasible commit. A downstream thermal blocker rolls every state family back.
One-iteration compliant-solver exhaustion abstains without state.

Composition-level equilibrium subdivision at 10, 20, and 40 steps has terminal
differences `1.2067e-10` and `1.6962e-10`. A 1,000-step, 10-second equilibrium replay
holds force at `98.1 N`, deformation at `0.981 m`, and stored energy at
`48.11805 J`; dissipation is nondecreasing and every step commits atomically. This
bounded equilibrium complements Round 348's transient Cauchy-subdivision proof; it
does not claim general closed-loop controller stability.

The audit exposed and corrected a latent ABI-v18 omission: contact input frame and
position/velocity units were not validated even though model units were. ABI v18 now
rejects those malformed inputs before writing, and its sealed 12/12 regression remains
green. ABI v19 is fixed-capacity and allocation-free. Its request/input/transform/
certificate/summary sizes are `64 / 144 / 168 / 22,960 / 104` bytes. Sampled timing
is reported in the canonical evidence and is not WCET.

## Claim boundary

This establishes deterministic, atomic, declared-model contact-load propagation from
finite compliant state through persistence and whole-body resource feasibility. It
does not establish sensor or material truth, continuum contact, feedback-controller
stability, actuator tracking, real-time deadlines, WCET, hardware safety, deployment,
or execution authority. Proposal-only remains true; runtime, hardware approval, and
execution authorization remain false. The overall project remains incomplete.
