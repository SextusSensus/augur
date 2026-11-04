# Round 128: Residual Control-Gap Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 6/6 gates passed**  
Evidence: `data/round-128-residual-control-gap-audit.json`

Round 128 exactly pairs the Round 127 controller with frozen old-controller,
fixed, and idle records. No simulation, model fitting, policy selection, or
threshold change occurs.

Across the failed friction-only and joint partitions, the summed passive-minus-
fixed gap by goal is:

| Goal | Summed cost gap |
|---|---:|
| `[0.00, 0.00]` | +0.37417 |
| `[0.20, -0.10]` | -13.55448 |
| `[0.20, +0.10]` | +11.48582 |
| `[0.25, 0.00]` | +3.27397 |

The `[0.20,+0.10] m` goal accounts for `75.89%` of all positive goal-level
gap, while its mirrored negative-lateral goal strongly favors the repaired
controller. Passive decay solved the dominant idle error; the remaining failure
is a directional action-effect or program-ranking asymmetry. The next audit must
compare mirrored state/action predictions and realized effects before changing
the model or controller.
