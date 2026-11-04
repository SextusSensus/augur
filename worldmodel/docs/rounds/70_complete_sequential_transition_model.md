# Round 70: Complete Sequential Transition Model

Date: 2026-08-09  
Result: **rejected (7/10 gates passed)**  
Evidence: `data/round-70-complete-sequential-transition-model.json`

## Model and selection

The complete transition model predicts next object position x/y, velocity x/y,
contact, and impulse from the nine deployable state/action fields. Contact-
overlap states are valid. Twenty-four candidates were selected through five
held-source-context folds; degree 2, ridge `10`, and contact threshold `0.25`
won, then refit on all 1,995 calibration branches. The 1,197 interpolation-
friction branches remained untouched until final evaluation.

## Structural results

Round 70 resolves both Round 69 structural failures:

- complete required recursive outputs: **pass**;
- support coverage at depths 0/1/2: **100% calibration and unseen**;
- contact balanced accuracy at every depth: `0.864–0.917`;
- finite/bounded outputs and causal feature boundary: **pass**.

## Quantitative results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 46.28% / 56.21% / 56.77% | 46.63% / 54.38% / 48.96% | fail; source requires 60% |
| Velocity | 44.70% / 40.29% / 35.33% | 44.08% / 41.50% / 33.66% | fail; source requires 40% |
| Impulse | 27.12% / 26.81% / 23.25% | 31.08% / 29.69% / 24.91% | fail; source requires 30% |

External thresholds pass for all three quantities. The failure is against the
stricter source authority bars, especially root position, depth-2 velocity, and
impulse at every source depth.

## Diagnosis

The single candidate and unweighted loss couple five continuous targets while
depth 2 contributes 1,715 of 1,995 source branches (85.96%). Selection therefore
optimizes the dominant deep-state distribution and permits weaker root/depth-1
or quantity-specific performance. This is not a reason to lower authority
thresholds. The next model should select position, velocity, impulse, and
contact heads independently and balance contexts/depths in fitting and
selection without exposing depth as an inference feature.

## Claim boundary

No complete recursive transition authority is accepted because three physical
accuracy gates fail. The checkpoint demonstrates full output plumbing and
support, but learned planning remains prohibited.

## Identities

- checkpoint identity: `fdd3dbd7f3f8fa4a4c6d5f746e0f9b9036ae53e43e506872b9de4180356da93d`;
- checkpoint file SHA-256: `4b33c4e0e2434b5479458b9b7e2535d1dc7edc91b5b34a4cdac27142c6493197`;
- support identity: `d427e249cf05176f3024ebc0f9265e83b5124440511dc200be2a5fc39f403c7d`;
- core audit SHA-256: `21d8390b8eea42325c1bd6c31d3231d1748c4464ef2d1d535f38af80c95938bd`;
- evidence file SHA-256: `2dfa19a37fe2f9fda07af6eedf4ad48c36500c6e9107b78db3e4384ec7da9b4a`.

## Next falsifiable step

Fit independently selected position, velocity, impulse, and contact heads with
equal total weight per source context and depth. Keep the same nine inference
features, full output contract, untouched external set, support gates, and
physical authority thresholds. Do not add depth, friction, role, or context as
model inputs.
