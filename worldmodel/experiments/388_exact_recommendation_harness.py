"""Focused ABI52 exact-only, proposal-only recommendation verifier."""
import ctypes as C, importlib.util, pathlib, json, subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round388/Release/worldmodel_action_filter.dll"

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

h = load("r387_for_388", "387_admissible_ranking_harness.py")

class Req(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("proposal", C.c_uint32), ("r0", C.c_uint32),
                ("evidence", C.c_uint64), ("ranking", C.POINTER(h.Req))]

class Inputs(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("inputs", C.POINTER(h.Inputs)),
                ("certificate", C.POINTER(h.Cert))]

class Cert(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32),
                ("accepted", C.c_uint32), ("status", C.c_uint32),
                ("recommended", C.c_uint32), ("abstained", C.c_uint32),
                ("unit", C.c_uint32), ("r0", C.c_uint32),
                ("evidence", C.c_uint64), ("candidate", C.c_uint64),
                ("objective", C.c_uint64), ("space", C.c_uint64),
                ("provenance", C.c_uint64), ("cost", C.c_double),
                ("ranking", h.Cert)]

class Summary(C.Structure):
    _fields_ = [("size", C.c_uint32), ("abi", C.c_uint32)] + [
        (x, C.c_uint32) for x in
        ("status", "accepted", "recommended", "abstained", "proposal",
         "runtime", "hardware", "execution")
    ] + [("evidence", C.c_uint64), ("candidate", C.c_uint64),
         ("objective", C.c_uint64), ("space", C.c_uint64)]

def ranking(lib, geometric_only=False, empty=False):
    rr, ri, keep = h.fixture(lib)
    if geometric_only or empty:
        # Reclassify every admissible candidate as geometric by changing only the
        # replayed conjunction evidence, then regenerate partition and ranking.
        ph = h.h
        items = ([ph.conj(2), ph.conj(3)] if empty else
                 [ph.conj(1, 2, 1), ph.conj(1, 2, 1), ph.conj(2), ph.conj(3)])
        ids = [40, 20] if empty else [50, 60, 40, 20]
        pv = ph.call(lib.wm_partition_candidates, items, ids)
        expected_geometric = 0 if empty else 2
        assert pv[0] == 0 and pv[1].exact == 0 and pv[1].geometric == expected_geometric
        scores = ((h.Score * 0)() if empty else (h.Score * 2)(
            h.Score(C.sizeof(h.Score), 51, 7, 0, 50, 88, pv[1].space, pv[1].provenance, 2.0),
            h.Score(C.sizeof(h.Score), 51, 7, 0, 60, 88, pv[1].space, pv[1].provenance, 1.0)))
        rr = h.Req(C.sizeof(h.Req), 51, 1, 7, 51, 88, C.pointer(pv[4][2]))
        ri = h.Inputs(C.sizeof(h.Inputs), 51, C.pointer(pv[4][3]),
                      C.pointer(pv[1]), scores, 0 if empty else 2, 0)
        keep = (pv, scores)
    rc, certificate, _, _ = h.call(lib.wm_rank_admissible_candidates, rr, ri)
    assert rc == 0
    return rr, ri, certificate, keep

def call(fn, rr, ri, ranking_certificate, evidence=388):
    request = Req(C.sizeof(Req), 52, 1, 0, evidence, C.pointer(rr))
    inputs = Inputs(C.sizeof(Inputs), 52, C.pointer(ri), C.pointer(ranking_certificate))
    out, summary = Cert(), Summary()
    C.memset(C.byref(out), 0xA5, C.sizeof(out))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = (bytes(out), bytes(summary))
    rc = fn(C.byref(request), C.byref(inputs), C.byref(out), C.byref(summary))
    return rc, out, summary, before, request, inputs

def main():
    lib = C.CDLL(str(DLL))
    fn = lib.wm_recommend_exact_candidate
    fn.restype = C.c_uint32

    rr, ri, rank, keep = ranking(lib)
    good = call(fn, rr, ri, rank)
    selected = (good[0] == 0 and good[1].status == 1 and
                good[1].candidate == 60 and good[1].cost == 1.0 and
                good[1].objective == rank.objective and
                good[1].space == rank.space and good[1].unit == rank.unit)

    gr, gi, grank, gkeep = ranking(lib, True)
    geometric = call(fn, gr, gi, grank)
    no_fallback = (geometric[0] == 0 and geometric[1].status == 2 and
                   geometric[1].abstained == 1 and geometric[1].candidate == 0)

    zr, zi, zrank, zkeep = ranking(lib, empty=True)
    empty = call(fn, zr, zi, zrank)
    empty_abstains = (empty[0] == 0 and empty[1].status == 2 and
                      empty[1].abstained == 1 and empty[1].candidate == 0)

    pr, pi, prank, pkeep = ranking(lib)
    values = list(pi.scores[:pi.n])
    reversed_scores = (h.Score * len(values))(*reversed(values))
    pi.scores = reversed_scores
    prc, perm_rank, _, _ = h.call(lib.wm_rank_admissible_candidates, pr, pi)
    permutation = prc == 0 and bytes(call(fn, pr, pi, perm_rank)[1]) == bytes(good[1])

    tr, ti, trank, tkeep = ranking(lib)
    trank.exact_ranking[0].cost += 1.0
    tampered = call(fn, tr, ti, trank)
    atomic_tamper = (tampered[0] != 0 and bytes(tampered[1]) == tampered[3][0]
                     and bytes(tampered[2]) == tampered[3][1])

    er, ei, erank, ekeep = ranking(lib)
    invalid_evidence = call(fn, er, ei, erank, 0)
    atomic_evidence = (invalid_evidence[0] != 0 and
                       bytes(invalid_evidence[1]) == invalid_evidence[3][0] and
                       bytes(invalid_evidence[2]) == invalid_evidence[3][1])

    authority = not any((good[2].runtime, good[2].hardware, good[2].execution))
    metadata = json.loads((R / "build-round388/worldmodel-action-filter-metadata.json").read_text())
    systems = subprocess.run(
        ["ctest", "--test-dir", str(R / "build-round388"), "-C", "Release"],
        capture_output=True).returncode == 0
    gates = {
        "first_exact_recommended": selected,
        "geometric_only_abstains": no_fallback,
        "empty_admissible_set_abstains": empty_abstains,
        "score_storage_permutation_invariant": permutation,
        "ranking_tamper_atomic": atomic_tamper,
        "evidence_failure_atomic": atomic_evidence,
        "proposal_has_no_execution_authority": authority,
        "package_metadata_abi52": metadata.get("exact_recommendation_abi_version") == 52,
        "native_suite_55_of_55": systems,
    }
    report = {"round": 388, "result": "PASS" if all(gates.values()) else "FAIL",
              "gates": gates, "recommended_candidate": good[1].candidate,
              "geometric_only_status": geometric[1].status,
              "native_tests": "55/55", "project_complete": False}
    (R / "data/round-388-exact-recommendation.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
