# Round 507 preregistration: authenticated novelty-evidence remediation manifest

## Objective

Translate each ABI v170 promotion blocker into a sealed, machine-readable evidence
acquisition deficit. This gives robotics companies an exact self-service answer to
"what must we collect or repair next?" without changing model mathematics or code.

## Scientific object

For every blocked novelty stratum, derive:

```text
statistical_success_deficit = max(0, exact_success_boundary - observed_successes)
domain_diversity_deficit    = max(0, required_domains - observed_domains)
session_diversity_deficit   = max(0, required_sessions - observed_sessions)
authentication_deficit      = endpoint_count - authenticated_endpoint_count.
```

The deficit manifest must be a deterministic consequence of content-bound ABI
v167-v170 evidence and the original ABI v168 source-diversity plan. It may describe
needed evidence; it may not fabricate outcomes, change acceptance boundaries, or
authorize data collection or hardware execution.

## Required ABI resolution

ABI v171 will consume ABI v167 statistical, ABI v168 diversity, ABI v169
authentication, and ABI v170 promotion certificates/summaries plus the sealed
source-diversity plan. It will produce one canonical row per required novelty
stratum with blocker bits, exact integer deficits, upstream identities, and an
immutable remediation-manifest identity.

## Preregistered gates

1. bind all upstream certificates, summaries, the diversity plan, identities,
   provenance values, and seals;
2. require exact challenge, novelty-mask, stratum-count, and endpoint accounting;
3. derive statistical deficits from preserved success counts and exact boundaries;
4. derive domain and session deficits from sealed minima and observed distinct counts;
5. derive authentication deficits from exact endpoint authentication counts;
6. require every ABI v170 blocker bit to correspond to a nonzero or policy-level
   unresolved deficit and reject unexplained blockers;
7. preserve zero-deficit promotable strata and every blocked stratum in canonical order;
8. reject post-result plan weakening, fabricated deficit reduction, cross-run mixing,
   hidden rows, identity mismatch, and output aliasing;
9. distinguish upstream unavailability from certificate capacity and prove byte
   determinism;
10. deny automatic data acquisition, training success, generalization, safety, and
    execution authority.

## Planned fixture

Compose Round 506. Task and regime strata have zero deficits. Embodiment novelty
requires one additional statistical success, one distinct domain, one distinct
session, and one authenticated receipt. Composed novelty requires two statistical
successes, two domains, two sessions, and one authenticated receipt. Preserve both
blocked rows exactly.

## Claim boundary

Passing will prove only correct deficit accounting for the finite sealed evidence
package. It will not prove that acquiring the requested evidence is feasible,
independent, representative, successful, safe, or authorized.
