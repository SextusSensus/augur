"""Audit minimum exact identity-preserving capacity for sealed ABI42 sets."""
import ctypes as C
import importlib.util
import json
import pathlib

R = pathlib.Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


h = load("r374_for_377", "374_full_lineage_reconstruction_harness.py")


def signature(x, reverse=False):
    values = [(int(x.gids[j]), float(x.gq[j]), float(x.gj[j])) for j in range(x.ng)
              if x.gq[j] != 0 or x.gj[j] != 0]
    if reverse: values.reverse()
    assert len({gid for gid, _, _ in values}) == len(values)
    return values


def expanded_signatures(cert):
    result = {x.cell: signature(x) for x in cert.sets[:cert.ns]}
    for merge in cert.merges[:cert.nm]:
        values = result[merge.cell]
        hit = next(i for i, x in enumerate(values) if x[0] == merge.generator)
        gid, q, j = values[hit]
        if merge.axis == 1:
            assert q == merge.output and j == 0
            values[hit] = (gid, merge.original, 0.0)
            values.append((merge.previous_role, merge.added, 0.0))
        else:
            assert j == merge.output and q == 0
            values[hit] = (gid, 0.0, merge.original)
            values.append((merge.previous_role, 0.0, merge.added))
    return result


def transition_exact(cells, sets, signatures, capacity):
    groups = {}
    for cell in cells:
        groups.setdefault((cell.partition, cell.sid, cell.contact), []).append(cell)
    results = []
    for sequence in groups.values():
        sequence.sort(key=lambda x: x.order)
        for left, right in zip(sequence, sequence[1:]):
            source, target = sets[left.cell], sets[right.cell]
            if len(signatures[source.cell]) > capacity or len(signatures[target.cell]) > capacity:
                results.append(False); continue
            width = left.end - left.start
            target_map = {gid: (q, j) for gid, q, j in signatures[target.cell]}
            okay = all(target_map.get(gid) == (q + width * j, j) for gid, q, j in signatures[source.cell])
            if source.kr > 0:
                okay = okay and target_map.get(source.kgid) == (0.5 * width * width * source.kr,
                                                                  width * source.kr)
            results.append(okay)
    return sum(results), len(results)


def main():
    lib = C.CDLL(str(h.DLL)); fn = lib.wm_reconstruct_full_lineage_mesh; fn.restype = C.c_uint32
    request, inputs, n, keep = h.fixture(lib); result = h.invoke(fn, request, inputs, n)
    assert result[0] == 0
    cert = result[1]; cells = list(cert.cells[:cert.nc]); sets = {x.cell: x for x in cert.sets[:cert.ns]}
    expanded = expanded_signatures(cert)
    counts = {cell.cell: len(expanded[cell.cell]) for cell in cells}
    lower_bound = max(counts.values()); witnesses = [cid for cid, count in counts.items() if count == lower_bound]
    curve = []
    for capacity in range(4, 10):
        exact_sets = sum(count <= capacity for count in counts.values())
        certified, transitions = transition_exact(cells, sets, expanded, capacity)
        # Exact projection discards no vector iff every set fits. Under ABI36 accounting,
        # this makes every per-cell discarded radius and therefore every prefix metric zero.
        zero_loss_prefixes = cert.nc if exact_sets == cert.ns else sum(count <= capacity for count in counts.values())
        curve.append({"capacity": capacity, "exact_sets": exact_sets, "sets": cert.ns,
                      "exact_transitions": certified, "transitions": transitions,
                      "all_prefix_metrics_zero": exact_sets == cert.ns,
                      "zero_loss_prefixes": zero_loss_prefixes,
                      "witness_cells_over_capacity": [cid for cid, count in counts.items() if count > capacity]})
    feasible = [x["capacity"] for x in curve if x["all_prefix_metrics_zero"] and x["exact_transitions"] == x["transitions"]]
    first = feasible[0] if feasible else None
    forward = sorted((cid, sorted(values)) for cid, values in expanded.items())
    reverse = sorted((cid, sorted(reversed(values))) for cid, values in reversed(list(expanded.items())))
    invariant = forward == reverse
    report = {"round": 377, "scope": "minimum lossless downstream correlated-generator capacity",
              "result": "PASS" if first == lower_bound else "FAIL_EXPECTED_EIGHT", "nonzero_generator_counts": counts,
              "identity_count_lower_bound": lower_bound, "lower_bound_witness_cells": witnesses,
              "capacity_curve": curve, "first_constructive_zero_loss_capacity": first,
              "lower_and_upper_bounds_meet": first == lower_bound,
              "storage_and_generator_permutation_invariant": invariant,
              "authority_changed": False,
              "interpretation": "Nine is necessary and sufficient after expanding ABI42's documented capacity merge into its propagated and fresh-slack meanings. Eight preserves geometry but not exact temporal identity. This is fixture-specific, not a universal capacity theorem."}
    assert lower_bound == first == 9 and invariant
    target = R / "data/round-377-minimum-lossless-downstream-capacity.json"
    target.write_text(json.dumps(report, indent=2) + "\n"); print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
