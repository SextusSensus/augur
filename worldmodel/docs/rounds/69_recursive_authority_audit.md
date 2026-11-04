# Round 69: Recursive Authority Audit

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-69-recursive-authority-audit.json`

## Question

Can the accepted Round 66 one-step model be used recursively across the Round
68 planning tree without oracle state substitution or unsupported extrapolation?

## Source-only support

The support contract uses exactly the 35 Round 65 training inputs. Each of the
nine raw feature bounds is extended by 25% of its source range; constant fields
receive `1e-9` tolerance. Friction, role, context, goal, utility, and tree
outcomes are excluded from support fitting. Unsupported and geometrically
overlapping branches abstain before the model is called.

## Coverage

| Role | Depth 0 | Depth 1 | Depth 2 |
|---|---:|---:|---:|
| Calibration | 100.00% | 14.29% | 3.27% |
| Unseen friction | 100.00% | 14.29% | 2.72% |

Only 196 of 3,192 branches receive model predictions. Most recursive refusals
are caused by contact-overlap geometry, followed by departure from the source
feature envelope. The preregistered recursive-coverage gate requires 80% in
calibration and 70% unseen at depths 1 and 2, so it fails decisively.

## Supported prediction quality

Where support is granted, prediction remains strong at every depth:

- calibration displacement RMSE: `0.01111`, `0.01113`, `0.01130 m`;
- unseen displacement RMSE: `0.01404`, `0.01392`, `0.01401 m`;
- calibration impulse RMSE: `0.07468`, `0.08056`, `0.09237 N*s`;
- unseen impulse RMSE: `0.06643`, `0.07039`, `0.08524 N*s`;
- contact balanced accuracy: 100% in every depth/role subset.

This shows abstention is discriminating useful local authority rather than
masking universally poor prediction.

## Output-completeness failure

Recursive state requires object position x/y and velocity x/y, contact, and
impulse. Round 66 authorizes only object x, contact, and impulse. Object y and
both velocity components are missing. Supplying them from the oracle, copying
the previous state, or inserting zeros would invalidate learned planning.

## Claim boundary

No recursive-planning authority is accepted. The support and abstention
mechanism is accepted diagnostically, but the model must be trained on
sequential contact states and output a complete next physical state before
search can begin.

## Identities

- support identity: `024e075add2bf8959d0dc4626f02bb580da6e5371fae553377eeae84569cb672`;
- support file SHA-256: `9f5944bef0e99d2a10e3d2de7fbd9d2ec5f587cb36356a6bc5b97d4552606d84`;
- core audit SHA-256: `9c61f82967bac1cea05b228a7a6964e8a96514fcfb0ee317c4898fe1d06dac82`;
- evidence file SHA-256: `09e99bbd43a2cbce4f68fe2009fb4e6e1db0e7baaad5a2efd6dbba1e6862c425`.

## Next falsifiable step

Train a complete transition model on calibration branches from depths 0, 1,
and 2, with source-context cross-validation and untouched friction evaluation.
Predict next object position x/y, velocity x/y, contact, and impulse; treat
contact overlap as a modeled state rather than an invalid geometry. Rebuild
support from sequential source inputs and require depth-wise coverage and
accuracy before planner scoring.
