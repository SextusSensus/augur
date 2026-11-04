# Round 514 preregistration: dependence-cluster remediation manifest

## Objective

Translate failed dependence-cluster axes into an exact, machine-readable evidence
remediation manifest that integrators can satisfy through data collection or explicit
evidence exclusion without changing mathematical code.

## Scientific distinction

Adding new evidence can increase distinct-cluster counts, but it cannot reduce the
multiplicity of an already overrepresented cluster. Multiplicity violations therefore
require explicit exclusions or replacement collection. ABI v178 must preserve this
distinction and must not describe every dependence problem as “collect more data.”

## Required ABI resolution

ABI v178 will consume the content-bound ABI v176 certificate and summary together
with their original cluster manifest and cluster policy. It will reconstruct exact
per-cluster counts, per-axis distinct-cluster deficits, and deterministic exclusion
candidates. It will expose per-axis lower bounds without claiming a globally minimal
joint multi-axis collection plan.

## Preregistered gates

1. bind the complete ABI v176 certificate/summary, cluster manifest, and policy;
2. reconstruct exact cluster membership and multiplicity for every stratum and axis;
3. compute `max(0, minimum_distinct - observed_distinct)` exactly;
4. compute exact excess memberships above maximum multiplicity;
5. emit canonical existing-unit exclusions for multiplicity repair;
6. emit new-cluster acquisition requirements separately from exclusions;
7. show that collecting new units alone cannot repair existing multiplicity excess;
8. preserve simultaneous parent-dataset and generator-process remediation needs;
9. reject omission, permutation, policy relaxation, identity substitution, aliases,
   and non-deterministic output; and
10. deny joint-plan optimality, independence, training causality, generalization,
    safety, controller, hardware, and execution authority.

## Planned fixture

The Round 512 composed stratum has four units in one parent-dataset cluster and one
generator-process cluster, while each axis requires four distinct clusters with
maximum multiplicity one. ABI v178 must report three new distinct clusters and three
canonical exclusions per failed axis. Because the same units violate both axes, it
must expose overlap but not claim that the independently computed per-axis remedies
constitute a unique or globally minimal joint plan.

## Claim boundary

Passing will prove exact finite remediation arithmetic for the declared cluster
ontology. It will not prove that collecting the proposed evidence causes learning,
that the ontology captures every common cause, or that promotion should follow before
a separate closure audit re-evaluates the new evidence.
