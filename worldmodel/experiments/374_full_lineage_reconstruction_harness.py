"""Round 374 native ABI42 full-lineage reconstruction verifier."""
import ctypes as C
import importlib.util
import json
import hashlib
import pathlib
import statistics
import subprocess
import time

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round374/Release/worldmodel_action_filter.dll"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


h = load("r368_for_374", "368_refined_mesh_replay_harness.py")
Cell, XSet, Growth, Baseline = h.Cell, h.XSet, h.h.h.Cert, h.Cert


class Req(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("proposal", C.c_uint32), ("reserved", C.c_uint32),
                ("evidence", C.c_uint64), ("replay", C.POINTER(h.Req))]


class Inputs(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("replay_inputs", C.POINTER(h.Inputs)),
                ("replay_certificate", C.POINTER(Baseline))]


class Merge(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("axis", C.c_uint32), ("merged", C.c_uint32),
                ("cell", C.c_uint64), ("generator", C.c_uint64),
                ("previous_role", C.c_uint64), ("original", C.c_double),
                ("added", C.c_double), ("output", C.c_double)]


class Cert(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("accepted", C.c_uint32), ("reconstructed", C.c_uint32),
                ("nc", C.c_uint32), ("ns", C.c_uint32),
                ("nm", C.c_uint32), ("useful", C.c_uint32),
                ("evidence", C.c_uint64), ("limiting", C.c_uint64),
                ("cells", Cell * 128), ("sets", XSet * 128),
                ("merges", Merge * 256), ("growth", Growth),
                ("baseline", Baseline)]


class Summary(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("status", C.c_uint32), ("accepted", C.c_uint32),
                ("reconstructed", C.c_uint32), ("nc", C.c_uint32),
                ("ns", C.c_uint32), ("nm", C.c_uint32),
                ("useful", C.c_uint32), ("proposal", C.c_uint32),
                ("runtime", C.c_uint32), ("hardware", C.c_uint32),
                ("execution", C.c_uint32), ("reserved", C.c_uint32),
                ("evidence", C.c_uint64), ("limiting", C.c_uint64),
                ("maximum", C.c_double), ("baseline_maximum", C.c_double)]


def invoke(fn, req, inputs, n):
    out, summary = Cert(), Summary()
    fused = (h.q.c18.In * max(n, 1))()
    for item in (out, fused, summary):
        C.memset(C.byref(item), 0xA5, C.sizeof(item))
    rc = fn(C.byref(req), C.byref(inputs), C.byref(out), fused, n, C.byref(summary))
    return rc, out, fused, summary, bytes(out), bytes(fused), bytes(summary)


def fixture(lib):
    replay_fn = lib.wm_replay_refined_mesh
    replay_fn.restype = C.c_uint32
    rr, ri, keep = h.fixture(lib)
    replay = h.call(replay_fn, rr, ri)
    assert replay[0] == 0
    baseline = Baseline.from_buffer_copy(replay[4])
    req = Req(C.sizeof(Req), 42, 1, 0, 0x37442, C.pointer(rr))
    inputs = Inputs(C.sizeof(Inputs), 42, C.pointer(ri), C.pointer(baseline))
    n = ri.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc
    return req, inputs, n, (rr, ri, keep, replay, baseline)


def main():
    lib = C.CDLL(str(DLL))
    fn = lib.wm_reconstruct_full_lineage_mesh
    fn.restype = C.c_uint32
    req, inputs, n, keep = fixture(lib)
    ri = keep[1]
    source_pi = ri.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents
    source_ri = ri.ri.contents.gi.contents.ci.contents.ri.contents
    before_cells = C.string_at(source_pi.cells, C.sizeof(Cell) * source_pi.ncell)
    before_sets = C.string_at(source_ri.sets, C.sizeof(XSet) * source_ri.ns)
    rc, out, fused, summary, ob, fb, sb = invoke(fn, req, inputs, n)
    transitions = out.growth.containment.transitions
    report = {
        "rc": rc, "accepted": out.accepted, "reconstructed": out.reconstructed,
        "cells": out.nc, "sets": out.ns, "merges": out.nm,
        "useful": out.useful, "certified": sum(x.certified for x in transitions[:out.growth.containment.nt]),
        "transitions": out.growth.containment.nt, "usable": sum(x.usable for x in out.growth.prefixes[:out.growth.np]),
        "prefixes": out.growth.np, "maximum": summary.maximum,
        "baseline_maximum": summary.baseline_maximum,
        "generator_counts": [x.ng for x in out.sets[:out.ns]],
        "merge_details": [(x.axis, x.cell, x.generator, x.original, x.added, x.output) for x in out.merges[:out.nm]],
    }
    print(report)
    expected = 7.502187651193396e-09
    assert rc == 0 and out.accepted and out.reconstructed
    assert report["transitions"] == report["certified"] == 7
    assert report["usable"] == 4 and report["prefixes"] == 9
    assert abs(summary.maximum - expected) <= 1e-23
    assert summary.maximum < summary.baseline_maximum
    assert max(report["generator_counts"]) <= 8
    assert out.useful == 0 and summary.useful == 0
    assert not any((summary.runtime, summary.hardware, summary.execution))
    containment = all(
        x.cq - sum(abs(x.gq[j]) for j in range(x.ng)) <= c.qlo <= c.qhi <= x.cq + sum(abs(x.gq[j]) for j in range(x.ng))
        and x.cj - sum(abs(x.gj[j]) for j in range(x.ng)) <= c.jlo <= c.jhi <= x.cj + sum(abs(x.gj[j]) for j in range(x.ng))
        for x in out.sets[:out.ns] for c in out.cells[:out.nc] if c.cell == x.cell)
    unique = all(len(set(x.gids[:x.ng])) == x.ng for x in out.sets[:out.ns])
    immutable = (before_cells == C.string_at(source_pi.cells, C.sizeof(Cell) * source_pi.ncell)
                 and before_sets == C.string_at(source_ri.sets, C.sizeof(XSet) * source_ri.ns))
    replays = [invoke(fn, *fixture(lib)[:3]) for _ in range(16)]
    deterministic = all(x[4:] == replays[0][4:] for x in replays)
    negative = []
    for kind in ("evidence", "certificate", "capacity", "alias"):
        xr, xi, xn, xkeep = fixture(lib)
        if kind == "evidence":
            xr.evidence = 0
        elif kind == "certificate":
            xi.replay_certificate.contents.hash += 1
        if kind == "capacity":
            value = invoke(fn, xr, xi, 0)
        elif kind == "alias":
            target, summ = Cert(), Summary()
            C.memset(C.byref(target), 0xA5, C.sizeof(target)); before = bytes(target)
            rc_alias = fn(C.byref(xr), C.byref(xi), C.byref(target),
                          C.cast(C.byref(target), C.POINTER(h.q.c18.In)), xn, C.byref(summ))
            negative.append((kind, rc_alias, rc_alias == 7 and bytes(target) == before)); continue
        else:
            value = invoke(fn, xr, xi, xn)
        negative.append((kind, value[0], value[0] != 0 and all(z == bytes([0xA5]) * len(z) for z in value[4:])))
    hr, hi, hkeep = h.fixture(lib, extra_j=0, ng=6, hybrid=True)
    replay_fn = lib.wm_replay_refined_mesh; replay_fn.restype = C.c_uint32
    hv = h.call(replay_fn, hr, hi); hc = Baseline.from_buffer_copy(hv[4])
    hreq = Req(C.sizeof(Req), 42, 1, 0, 0x37442, C.pointer(hr)); hin = Inputs(C.sizeof(Inputs), 42, C.pointer(hi), C.pointer(hc))
    hn = hi.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc
    abstention = invoke(fn, hreq, hin, hn)
    hybrid = (abstention[0] == 0 and not abstention[3].accepted
              and abstention[5] == bytes([0xA5]) * len(abstention[5]))
    times = []
    for _ in range(32):
        xr, xi, xn, xkeep = fixture(lib); start = time.perf_counter_ns(); invoke(fn, xr, xi, xn); times.append(time.perf_counter_ns() - start)
    meta = json.loads((R / "build-round374/worldmodel-action-filter-metadata.json").read_text())
    ctest = subprocess.run(["ctest", "--test-dir", str(R / "build-round374"), "-C", "Release", "--output-on-failure"], capture_output=True, text=True)
    source = (R / "native/worldmodel_full_lineage_reconstruction.cpp").read_bytes()
    systems = (meta["package_version"] == "0.42.0" and meta["full_lineage_reconstruction_abi_version"] == 42
               and ctest.returncode == 0 and "45/45" in ctest.stdout
               and all(token not in source.decode() for token in ("new ", "malloc(", "calloc(", "realloc(", "free("))
               and deterministic)
    gates = [
        ("cell_interval_containment", containment),
        ("full_lineage_unique_generator_identity", unique),
        ("all_seven_transitions_certified", report["certified"] == report["transitions"] == 7),
        ("independent_round373_maximum_reproduced", abs(summary.maximum - expected) <= 1e-23),
        ("strict_improvement_over_abi38", summary.maximum < summary.baseline_maximum),
        ("eight_slot_capacity_and_explicit_merge", max(report["generator_counts"]) <= 8 and out.nm == 1),
        ("hybrid_ambiguity_atomic_abstention", hybrid),
        ("evidence_certificate_capacity_alias_atomic_failure", all(x[2] for x in negative)),
        ("input_immutability", immutable),
        ("deterministic_fixed_allocation_package_c17_authority", systems),
    ]
    final = {"round": 374, "scope": "native ABI42 full-lineage mesh reconstruction",
             "result": "PASS" if all(v for _, v in gates) else "FAIL",
             "gates": [{"name": name, "pass": bool(value)} for name, value in gates],
             "summary": report | {"negative": negative, "replays": 16,
                 "timing_ns": {"median": int(statistics.median(times)), "maximum": max(times), "wcet_claim": False},
                 "source_sha256": hashlib.sha256(source).hexdigest(), "native_tests": "45/45",
                 "project_complete": False}}
    target = R / "data" / ("round-374-full-lineage-reconstruction.json" if final["result"] == "PASS" else "round-374-full-lineage-reconstruction-partial.json")
    target.write_text(json.dumps(final, indent=2) + "\n")
    print(json.dumps(final, indent=2))
    return 0 if final["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
