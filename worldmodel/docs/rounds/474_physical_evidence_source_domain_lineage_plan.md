# Round 474 preregistration: physical-evidence source-domain lineage

## Objective

Bind every physical-regime evidence receipt to an explicit acquisition domain so the
system can distinguish repeated observations from one source from evidence spanning
different robots, environments, sessions, and simulator configurations. Preserve
real-hardware, simulator, calibrated-estimator, direct-sensor, and operator-declared
origins without treating source diversity as truth or representativeness.

## Preregistered gates

1. independently validate and content-bind an ABI v136 descriptor and its four
   contributing receipt identities to four source-domain lineage records;
2. require one-to-one quantity and receipt pairing with no missing, duplicate, crossed,
   or extra lineage record;
3. record acquisition domain, environment, session, platform, device or simulator,
   embodiment, and provenance identities as nonzero typed fields where applicable;
4. distinguish real hardware, simulator, replay, synthetic generator, and operator
   declaration without collapsing them into a single physical-evidence category;
5. require simulator records to bind simulator build, scene/configuration, and seed
   identities while never promoting simulator state to real-world sensor truth;
6. require hardware records to bind platform and device identities while never
   inferring calibration, accuracy, or safety from their presence;
7. preserve the ABI v136 evidence-derived regime key, observation, clock, tick,
   partition, receipt, calibration, and uncertainty lineage exactly;
8. report exact unique counts for environments, sessions, platforms, and source-domain
   kinds, plus repeated-source dependence indicators, without claiming statistical
   independence;
9. reject incompatible source kinds, absent conditional identifiers, mixed
   observation lineage, hidden tails, reserved fields, malformed identities, and
   aliases atomically;
10. expose deterministic C17 ABI v138 while denying source truth, calibration
    correctness, independence, environmental completeness, representativeness,
    confidence, causal identification, safety, hardware approval, and execution
    authority.

## Claim boundary

Passing will make the acquisition origin and repeated-source structure of supplied
physical evidence auditable. It will not prove that any source is accurate, that
multiple identifiers imply independent samples, or that the observed domains cover
deployment conditions.
