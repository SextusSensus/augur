# Round 100: Block-Regularized Terminal Outcome

Date: 2026-08-09  
Result: **rejected (6/10 gates passed)**  
Evidence: `data/round-100-block-regularized-terminal-outcome.json`  
Evidence SHA-256: `54e17e20a7120ca57851c9a89caf06dce807e54446d925e7185731953a2a0d3e`

## Experiment

Round 100 reuses the exact Round 99 branches and evaluates twelve Cartesian
base/state and mechanism ridge pairs. Independently optimized no-state and
no-mechanism references define feasibility before performance ordering. No
candidate satisfies both 10% causal-dependence constraints.

The diagnostic winner uses base ridge `100` and mechanism ridge `1000`:

- source/untouched aggregate physical error: `0.2129`/`0.2243`;
- mechanism-ablation degradation: `9.57%`, narrowly below `10%`;
- state-ablation degradation: `-6.42%`; the optimized no-state model is better;
- source/untouched ranking regret: `0.1664`/`0.1843`;
- untouched Spearman rho: `0.0175`.

Lineage, population, sibling/anchor identity, physical error, strict refusals,
finite inference, and independent reproduction pass. Feasible selection, state
dependence, mechanism dependence, and ranking fail.

## Interpretation and next step

Penalty separation alone does not resolve the architectural conflict. Coordinate
errors show that explicit state strongly helps displacement and velocity, while
mechanism features chiefly help cumulative impulse and can harm kinematic heads.
One shared feature family and penalty pair forces incompatible statistical
requirements across physical quantities.

No block-regularized authority is accepted. Round 101 should preregister
quantity-specific heads: a state-conditioned kinematics head and a separately
mechanism-conditioned interaction/impulse head, with an interpretable source-
selected conditioning mask. The reconstructed analytic objective must still
gate final ranking. Closed-loop and hardware authority remain absent.
