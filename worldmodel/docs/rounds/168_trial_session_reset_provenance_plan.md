# Round 168 Plan: Trial, Session, and Reset Provenance

Date: 2026-08-10  
Status: preregistered; implementation in progress  
Training calls permitted: 0

Every future-test causal group must map exactly once to a unique trial, reset
event, and raw log, with environment snapshot, UTC interval, device/firmware,
protocol, pseudonymous operator, calibration-validity, clock, and attestation
artifacts. All referenced evidence must be checksum-verified, ingested into a
portable package, and remain valid after source deletion and relocation.

This round validates structural provenance and an operator no-code workflow.
Self-attestation cannot establish independent physical collection; external
attestation and physical cluster independence must remain false.
