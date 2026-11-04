# Round 519: terminal joint-persistence lineage renewal

## Result

**PASS.** ABI v183 verifies that terminal non-reuse and dependence-cluster evidence
derive from the exact authenticated evidence trajectory accepted by the cycle-aligned
ABI v182 joint-persistence audit.

The focused harness passed every preregistered gate, and the complete native suite
passed **186/186** tests.

## What was implemented

- `wm_verify_terminal_joint_persistence_lineage_renewal` and its C ABI v183 types;
- exact content binding for the ABI v182 joint certificate, both trajectory manifests,
  alignment manifest, terminal ABI v174 non-reuse chain, and terminal ABI v176 cluster
  chain;
- terminal-cycle checks tying the evidence cycle, cluster cycle, and non-reuse
  certificate identity together;
- per-stratum renewal eligibility as the conjunction

  $$R_s = J_s \land N_s \land C_s,$$

  where $J_s$ is observed joint persistence, $N_s$ is terminal non-reuse-policy
  satisfaction, and $C_s$ is terminal cluster sufficiency;
- distinct unavailable-upstream and output-capacity abstentions; and
- atomic rejection for stale lineage, identity substitution, alignment mutation,
  non-reuse or cluster mutation, reserved fields, cross-run joins, and output aliasing.

## Scientific controls

The positive fixture regenerates ABI v174 and ABI v176 terminal evidence from the
exact positive ABI v173 certificate consumed by ABI v182. All four declared strata
are renewal-eligible.

The complete-negative fixture has a structurally valid, exactly linked chain but one
stratum lacks joint persistence. ABI v183 completes without abstaining and blocks
that stratum. This separates scientific failure from malformed input.

The stale-lineage control replaces only the terminal chain with a chain derived from
an older negative evidence certificate. Matching shapes and cycle metadata cannot
substitute for exact derivation; the request is rejected without modifying outputs.

## Verification evidence

- focused report: `data/round-519-terminal-joint-persistence-lineage-renewal.json`;
- focused harness: `experiments/519_terminal_joint_persistence_lineage_renewal_harness.py`;
- complete native build and CTest: 186/186 passed;
- installed-package downstream C consumer: configured, compiled, linked, and ran;
- source and installed ABI v183 header SHA-256:
  `681B1806602C80996F37341DBA7DDE8B1EA496EFA3DD4A6BAC1C9C8458D4355D`.

## Claim boundary

This result supports finite, exact terminal-lineage renewal eligibility for the
declared evidence. It does **not** prove statistical independence, causal training
effect, indefinite future persistence, arbitrary-environment generalization, general
robotics competence, or safety. It does not authorize a controller, runtime,
hardware, policy, or physical execution.

