"""Decompose ABI42/ABI36 representation inflation by generator origin."""
import ctypes as C
import importlib.util
import json
import pathlib

R = pathlib.Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


h = load("r374_for_375", "374_full_lineage_reconstruction_harness.py")
CATEGORIES = ("initial", "curvature", "cell_slack")


def add(a, b):
    return {k: a.get(k, 0.0) + b.get(k, 0.0) for k in CATEGORIES}


def scale(a, x):
    return {k: a.get(k, 0.0) * x for k in CATEGORIES}


def decompose(out, req, reverse_groups=False, reverse_generators=False):
    cells = {x.cell: x for x in out.cells[:out.nc]}
    sets = {x.cell: x for x in out.sets[:out.ns]}
    groups = {}
    cell_values = list(cells.values())
    if reverse_groups: cell_values.reverse()
    for cell in cell_values:
        groups.setdefault((cell.partition, cell.sid, cell.contact), []).append(cell)
    # Component vectors are retained per generator; this exposes additions to a merged axis.
    components = {}
    for sequence in groups.values():
        sequence.sort(key=lambda x: x.order)
        first = sets[sequence[0].cell]
        indices = list(range(first.ng));
        if reverse_generators: indices.reverse()
        components[first.cell] = {first.gids[j]: ({"initial": first.gq[j]}, {"initial": first.gj[j]}) for j in indices}
        for previous_cell, current_cell in zip(sequence, sequence[1:]):
            previous, current = sets[previous_cell.cell], sets[current_cell.cell]
            width = previous_cell.end - previous_cell.start
            predicted = {}
            prior_items = list(components[previous.cell].items())
            if reverse_generators: prior_items.reverse()
            for gid, (qparts, jparts) in prior_items:
                predicted[gid] = (add(qparts, scale(jparts, width)), dict(jparts))
            if previous.kr > 0:
                predicted[previous.kgid] = ({"curvature": 0.5 * width * width * previous.kr},
                                            {"curvature": width * previous.kr})
            actual = {}
            indices = list(range(current.ng))
            if reverse_generators: indices.reverse()
            for j in indices:
                gid, q, jj = current.gids[j], current.gq[j], current.gj[j]
                qp, jp = predicted.get(gid, ({}, {})); qp, jp = dict(qp), dict(jp)
                dq, dj = q - sum(qp.values()), jj - sum(jp.values())
                if abs(dq) > 1e-30: qp["cell_slack"] = qp.get("cell_slack", 0.0) + dq
                if abs(dj) > 1e-30: jp["cell_slack"] = jp.get("cell_slack", 0.0) + dj
                actual[gid] = (qp, jp)
            components[current.cell] = actual
    reduction = out.growth.containment.reduction
    reduction_request = req.replay.contents.rr.contents.gr.contents.cr.contents.rr.contents
    qscale, jscale = reduction_request.qs, reduction_request.js
    by_cell = {x.output.cell: x for x in reduction.sets[:reduction.ns]}
    rows = []
    for sequence in groups.values():
        sequence.sort(key=lambda x: x.order); cumulative_q = {k: 0.0 for k in CATEGORIES}; cumulative_j = dict(cumulative_q)
        for pos, cell in enumerate(sequence):
            if pos:
                width = sequence[pos - 1].end - sequence[pos - 1].start
                cumulative_q = add(cumulative_q, scale(cumulative_j, width))
            reduced = by_cell[cell.cell]; source = sets[cell.cell]
            # ABI34 preserves the two largest non-remainder generators and discards every other source generator.
            # Remainder IDs in reduced output can represent aggregates; source identity decides preservation.
            scored = []
            for j in range(source.ng):
                gid = source.gids[j]
                if gid in (source.rqid, source.rjid): continue
                score = (source.gq[j] / qscale) ** 2 + (source.gj[j] / jscale) ** 2
                scored.append((-score, gid, j))
            keep_indices = {z[2] for z in sorted(scored)[:2]} if source.ng > 4 else set(range(source.ng))
            local_q = {k: 0.0 for k in CATEGORIES}; local_j = dict(local_q)
            if source.ng > 4:
                for j in range(source.ng):
                    if j in keep_indices: continue
                    qp, jp = components[cell.cell][source.gids[j]]
                    # The fixture is sign-coherent; enforce additivity rather than hiding cancellation.
                    assert abs(abs(source.gq[j]) - sum(abs(v) for v in qp.values())) <= 1e-30
                    assert abs(abs(source.gj[j]) - sum(abs(v) for v in jp.values())) <= 1e-30
                    for k, v in qp.items(): local_q[k] += abs(v)
                    for k, v in jp.items(): local_j[k] += abs(v)
            assert abs(sum(local_q.values()) - reduced.rq) <= 1e-30
            assert abs(sum(local_j.values()) - reduced.rj) <= 1e-30
            cumulative_q = add(cumulative_q, local_q); cumulative_j = add(cumulative_j, local_j)
            metric_parts = {k: cumulative_q[k] / qscale + cumulative_j[k] / jscale for k in CATEGORIES}
            prefix = next(x for x in out.growth.prefixes[:out.growth.np] if x.cell == cell.cell)
            assert abs(sum(metric_parts.values()) - prefix.metric) <= 1e-23
            dominant = max(CATEGORIES, key=lambda k: metric_parts[k])
            rows.append({"order": cell.order, "cell_id": cell.cell, "set_id": source.setid,
                         "usable": bool(prefix.usable), "metric": prefix.metric,
                         "q_radius": prefix.eq, "j_radius": prefix.ej,
                         "metric_components": metric_parts, "dominant": dominant,
                         "local_discard_q": local_q, "local_discard_j": local_j})
    failed = [x for x in rows if not x["usable"]]
    return sorted(rows, key=lambda x: (x["cell_id"], x["set_id"]))


def main():
    lib = C.CDLL(str(h.DLL)); fn = lib.wm_reconstruct_full_lineage_mesh; fn.restype = C.c_uint32
    req, inputs, n, keep = h.fixture(lib); value = h.invoke(fn, req, inputs, n)
    assert value[0] == 0
    out = value[1]
    reduction_request = req.replay.contents.rr.contents.gr.contents.cr.contents.rr.contents
    qscale, jscale = reduction_request.qs, reduction_request.js
    threshold = req.replay.contents.rr.contents.gr.contents.limit
    rows = decompose(out, req)
    permuted = decompose(out, req, reverse_groups=True, reverse_generators=True)
    invariant = rows == permuted
    assert invariant
    failed = [x for x in rows if not x["usable"]]
    report = {"round": 375, "scope": "ABI42 post-reconstruction inflation decomposition",
              "threshold": threshold, "q_scale": qscale, "j_scale": jscale,
              "prefixes": rows, "failed_prefixes": len(failed),
              "dominant_failed_sources": {k: sum(x["dominant"] == k for x in failed) for k in CATEGORIES},
              "storage_and_generator_permutation_invariant": invariant,
              "diagnostic_only_counterfactual": {
                  "remove_curvature_loss_worst_metric": max(x["metric_components"]["cell_slack"] for x in rows),
                  "valid_certificate": False,
                  "reason": "zeroing discarded curvature would understate certified uncertainty"
              }}
    target = R / "data/round-375-post-reconstruction-inflation-decomposition.json"
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
