# Round 675 Post-Verdict Product Gap Audit

Round 675 is scientifically complete but rejected. Overall research-to-product
completion remains **97.34%**, leaving **2.66 weighted points**. The remaining work is
not one homogeneous model-training task.

## Two independent paths

The scientific successor path repairs the failed matched-action mean-advantage gate.
It requires a new preregistered hypothesis, development-only action-ranking training,
fresh protected roles, and another zero-retry verdict. Passing it would strengthen the
three-task simulator claim, but repeating an already-counted simulator scope earns no
automatic product percentage.

The product-completion path supplies evidence still absent from the declared rubric:

| Priority | Gap | Weighted points | Evidence needed |
| --- | --- | ---: | --- |
| 1 | perception integration | 0.90 | Calibrated real sensor drivers feeding the modality-agnostic structured plugin boundary, including association, uncertainty, and fail-closed behavior. The core model still does not need a visual encoder. |
| 2 | simulator/hardware integration | 0.70 | Authentic HIL and real-robot trials through maintained drivers and controller/fieldbus interfaces. |
| 3 | independent safety | 0.60 | Independent process/electrical supervision, timing evidence, physical braking tests, and a declared safety-integrity boundary. |
| 4 | counterfactual abstraction | 0.16 | Learned calibrated rollouts plus task-level causal abstraction beyond fixed bounded branches. |
| 5 | broader physics | 0.12 | Measured parameters and an explicitly broader dynamics class without misusing rigid-body fixtures as evidence. |
| 6 | continuous policy feedback | 0.08 | Real closed-loop adaptation under the independent supervisor. |
| 7 | publication synthesis | 0.05 | Publication-grade mathematical and experimental synthesis with reproducible artifact mapping. |
| 8 | maintained embodiment adapters | 0.05 | Maintained real company/robot SDK adapters beyond virtual configuration evidence. |
|  | **Total** | **2.66** |  |

## Decision consequence

The next scientific round and the hardware/product track can proceed independently.
The recommended order is to preregister the scientific fix without training against
the sealed result, while selecting one authentic robot/HIL target and independent
safety authority. Hardware execution must not begin until its own authorization and
safety gates exist.

The authoritative machine-readable audit is
`data/round675-post-verdict-product-gap-audit.json`. Completion, deployment approval,
and physical execution authority remain false.
