"""Test what temporal-curvature innovation is justified by marginal intervals alone."""
import ctypes as C
import importlib.util
import json
import math
import pathlib

R = pathlib.Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


h = load("r374_for_376", "374_full_lineage_reconstruction_harness.py")


def main():
    lib = C.CDLL(str(h.DLL)); fn = lib.wm_reconstruct_full_lineage_mesh; fn.restype = C.c_uint32
    request, inputs, n, keep = h.fixture(lib); result = h.invoke(fn, request, inputs, n)
    assert result[0] == 0
    certificate = result[1]
    groups = {}
    for cell in certificate.cells[:certificate.nc]:
        groups.setdefault((cell.partition, cell.sid, cell.contact), []).append(cell)
    lineages = []
    for key, cells in groups.items():
        cells.sort(key=lambda x: x.order)
        intervals = [(x.klo, x.khi) for x in cells]
        identical = all(x == intervals[0] for x in intervals)
        lo, hi = intervals[0]; radius = (hi - lo) / 2
        # Existential coupling: choose the same member of K in every cell.
        existential_innovation = 0.0 if identical else max(
            max(abs(blo - ahi), abs(bhi - alo)) for (alo, ahi), (blo, bhi) in zip(intervals, intervals[1:]))
        # Universal coupling: without joint evidence, every pair in K_t x K_{t+1}
        # remains possible, so eta = k_{t+1}-k_t spans [lo_next-hi, hi_next-lo].
        transitions = []
        for (alo, ahi), (blo, bhi) in zip(intervals, intervals[1:]):
            dlo, dhi = blo - ahi, bhi - alo
            transitions.append({"difference_interval": [dlo, dhi],
                                "minimum_universal_radius": max(abs(dlo), abs(dhi))})
        universal = max((x["minimum_universal_radius"] for x in transitions), default=0.0)
        accumulated_radius = [radius + order * universal for order in range(len(cells))]
        lineages.append({"identity": list(key), "cell_count": len(cells), "intervals": intervals,
                         "identical_marginals": identical, "marginal_radius": radius,
                         "existential_persistent_innovation_radius": existential_innovation,
                         "universally_sound_innovation_radius": universal,
                         "difference_transitions": transitions,
                         "independent_box_accumulated_radius": accumulated_radius,
                         "preserves_original_marginal_radius": all(x <= radius for x in accumulated_radius)})
    existential_zero = all(x["existential_persistent_innovation_radius"] == 0 for x in lineages)
    universal_nonzero = all(x["universally_sound_innovation_radius"] > 0 for x in lineages)
    exact_marginal_failure = all(not x["preserves_original_marginal_radius"] for x in lineages)
    report = {
        "round": 376, "scope": "temporal curvature innovation from marginal interval evidence",
        "result": "FAIL_PHYSICAL_SUPPORT",
        "lineages": lineages,
        "gates": {
            "all_original_curvature_intervals_extracted": sum(x["cell_count"] for x in lineages) == certificate.nc,
            "favorable_zero_innovation_coupling_exists": existential_zero,
            "zero_innovation_is_universally_justified": False,
            "unrestricted_joint_sequences_require_nonzero_innovation": universal_nonzero,
            "independent_box_innovation_preserves_tight_marginals": not exact_marginal_failure,
            "threshold_scales_or_authority_changed": False,
        },
        "decision": "Marginal intervals alone do not identify temporal curvature dependence. A persistent zero-innovation model would add an unsupported correlation; the universally sound independent-box model expands rather than reduces uncertainty.",
        "next_valid_intervention": "Increase the downstream correlated-generator capacity and preserve the already certified ABI42 axes."
    }
    assert all(math.isfinite(x["universally_sound_innovation_radius"]) for x in lineages)
    target = R / "data/round-376-temporal-curvature-innovation.json"
    target.write_text(json.dumps(report, indent=2) + "\n"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
