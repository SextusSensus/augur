# Round 275 - Sequential elastoplastic-Moreau audit

Date: 2026-08-11

## Result

FAIL, 8/10 preregistered gates.

The normal Moreau step and elastoplastic constitutive step each retain their own
certificates, but direct sequential composition is neither graph-wide feasible
nor globally passive.

## Sealed evidence

- Random coupled populations: `1,000`, through eight contacts.
- Graphs above final-penetration gate: `634`.
- Maximum final penetration: `1.14316`.
- Graphs above combined-energy gate: `179`.
- Maximum positive kinetic-plus-stored energy: `105.969`.
- Normal complementarity / positive normal energy: `0 / 0`.
- Negative constitutive dissipation: `0`.
- Cone / tangency residuals: `1.42e-14 / 2.84e-14`.
- Tangent momentum residual: `8.88e-15`.
- Contact/body/world equivariance errors: `0`.

## Interpretation

Tangential force changes normal velocity through full rigid-body mobility. Reusing
the normal-only gaps after applying tangent traction would hide this failure; this
audit recomputes them from the final velocity. Likewise, constitutive passivity
does not absorb the finite kinetic quadratic introduced by an explicit force
impulse.

The repair must solve jointly

`M(v_1-v_free)=J_n^T lambda+dt B^T t_1`,

normal complementarity at `v_1`, and elastoplastic radial return using
`Delta s=dt Bv_1`. Dotting momentum with `v_1` combines the endpoint constitutive
balance and normal complementarity into a nonpositive kinetic-plus-stored energy
change, including a nonnegative backward-Euler numerical dissipation term.

## Claim boundary

This round rejects sequential persistent friction integration. It does not reject
either child law in isolation. A joint implicit normal-tangent solve is required.

Artifacts:

- `src/sequential_elastoplastic_moreau.py`
- `experiments/275_sequential_elastoplastic_moreau_audit_harness.py`
- `data/round-275-sequential-elastoplastic-moreau-audit.json`
- `docs/rounds/275_sequential_elastoplastic_moreau_audit_plan.md`

