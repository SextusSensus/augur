"""Focused logical ABI94 finite conservative risk-frontier verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round430/Release/worldmodel_action_filter.dll"
MAX = 16

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

p = load("r429_for_430", "429_risk_dominance_comparison_harness.py")

class Req(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "proposal", "revision", "count", "chance_kind",
                 "reserved0", "reserved1")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "frontier", "provenance", "limit_num", "limit_den")]
    _fields_ += [("candidates", p.Bundle * MAX)]

class Cert(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "accepted", "status", "valid", "revision", "count",
                 "admissible_count", "frontier_count", "chance_kind", "reserved0",
                 "reserved1")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "frontier", "provenance", "limit_num", "limit_den",
                  "objective", "constraints", "embodiment", "space", "clock",
                  "alpha_num", "alpha_den")]
    _fields_ += [("candidate_ids", C.c_uint64 * MAX),
                 ("context_identities", C.c_uint64 * MAX),
                 ("witness_ids", C.c_uint64 * MAX),
                 ("admissible", C.c_uint32 * MAX),
                 ("on_frontier", C.c_uint32 * MAX),
                 ("relation", C.c_uint8 * (MAX * MAX))]

class Summary(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "status", "accepted", "valid", "proposal", "count",
                 "admissible_count", "frontier_count", "runtime", "hardware",
                 "execution", "selection", "policy", "safety")]
    _fields_ += [("frontier", C.c_uint64)]

def invoke(lib, candidates, limit=(1, 2), mutate=None):
    request = Req()
    request.size, request.abi, request.proposal, request.revision = C.sizeof(Req), 94, 1, 1
    request.count, request.chance_kind = len(candidates), 3
    request.evidence, request.frontier, request.provenance = 430, 9401, 9402
    request.limit_num, request.limit_den = limit
    for i, candidate in enumerate(candidates[:MAX]):
        request.candidates[i] = p.Bundle(C.pointer(candidate[0]), C.pointer(candidate[1]),
                                         C.pointer(candidate[2]))
    if mutate:
        mutate(request)
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc = lib.wm_construct_finite_risk_frontier(C.byref(request), C.byref(certificate),
                                                C.byref(summary))
    return rc, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def clone_candidate(candidate):
    return tuple(type(x).from_buffer_copy(bytes(x)) for x in candidate)

def ids(certificate, flag):
    return [certificate.candidate_ids[i] for i in range(certificate.count) if flag[i]]

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_construct_finite_risk_frontier.restype = C.c_uint32
    base_risk, tree, keep = p.ctx.parents(lib)
    context_result = p.ctx.call(lib, base_risk, tree)
    assert context_result[0] == 0
    base_context, base_agg = context_result[1], keep[2]
    make = lambda serial, expected, cvar, possible=0: p.make_candidate(
        lib, base_context, base_risk, base_agg, serial, expected, cvar, possible)

    best = make(101, (0.1, 0.2), (0.2, 0.3))
    worse = make(202, (0.5, 0.6), (0.7, 0.8))
    worst = make(303, (0.8, 0.9), (0.9, 1.0))
    crossed = make(404, (0.5, 0.6), (0.1, 0.15))
    overlap = make(505, (0.15, 0.4), (0.25, 0.5))
    bad_chance = make(606, (0.01, 0.02), (0.02, 0.03), 240)
    bad_chance2 = make(707, (0.7, 0.8), (0.8, 0.9), 240)

    singleton = invoke(lib, [best])
    singleton_ok = (singleton[0] == 0 and singleton[1].frontier_count == 1 and
                    ids(singleton[1], singleton[1].on_frontier) == [best[0].candidate])
    all_indeterminate = invoke(lib, [best, overlap])
    indeterminate_ok = (all_indeterminate[0] == 0 and
                        all_indeterminate[1].frontier_count == 2 and
                        all_indeterminate[1].relation[1] == 3)
    dominated = invoke(lib, [worst, best, worse])
    dominated_ids = ids(dominated[1], dominated[1].on_frontier)
    witness_ok = (dominated[0] == 0 and dominated_ids == [best[0].candidate] and
                  all(dominated[1].witness_ids[i] == best[0].candidate
                      for i in range(dominated[1].count)
                      if not dominated[1].on_frontier[i]))
    multiple = invoke(lib, [worst, crossed, best])
    multiple_ok = (multiple[0] == 0 and
                   set(ids(multiple[1], multiple[1].on_frontier)) ==
                   {best[0].candidate, crossed[0].candidate})
    empty = invoke(lib, [bad_chance, bad_chance2])
    empty_ok = (empty[0] == 0 and empty[1].status == 2 and
                empty[1].admissible_count == empty[1].frontier_count == 0)

    baseline = invoke(lib, [best, worse, worst, crossed])
    permutations = ([crossed, worst, best, worse], [worse, best, crossed, worst],
                    [worst, crossed, worse, best])
    permutation_ok = baseline[0] == 0 and all(
        bytes(invoke(lib, order)[1]) == bytes(baseline[1]) for order in permutations)
    matrix_ok = True
    for i in range(baseline[1].count):
        for j in range(baseline[1].count):
            x = baseline[1].relation[i * MAX + j]
            y = baseline[1].relation[j * MAX + i]
            matrix_ok &= (x == y == 0) if i == j else ((x, y) in ((1, 2), (2, 1), (3, 3)))

    bad = [invoke(lib, [best, best])]
    for field in ("objective", "constraints", "embodiment", "space", "clock",
                  "alpha_num", "alpha_den"):
        altered = clone_candidate(worse)
        setattr(altered[0], field, getattr(altered[0], field) + 1)
        bad.append(invoke(lib, [best, altered]))
    stale = clone_candidate(worse)
    stale[0].expected_upper += 0.01
    bad.append(invoke(lib, [best, stale]))
    bad.append(invoke(lib, [], mutate=lambda request: setattr(request, "count", 17)))
    bad.append(invoke(lib, [best], mutate=lambda request: setattr(
        request.candidates[1], "context", C.pointer(worse[0]))))
    overflow_a, overflow_b = clone_candidate(best), clone_candidate(worse)
    for candidate in (overflow_a, overflow_b):
        candidate[2].common_den = 2**64 - 1
        candidate[2].possible_nums[2] = 2**64 - 1
        candidate[1].aggregation_identity = p.aggmod.identity(lib, candidate[2])
        candidate[0].risk_identity = p.aggmod.identity(lib, candidate[1])
    bad.append(invoke(lib, [overflow_a, overflow_b], (2**64 - 2, 2**64 - 1)))
    rejection_ok = all(rejected_atomically(result) for result in bad)

    authority_ok = not any((baseline[2].runtime, baseline[2].hardware,
                            baseline[2].execution, baseline[2].selection,
                            baseline[2].policy, baseline[2].safety))
    metadata = json.loads((R / "build-round430/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round430"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "singleton_and_all_indeterminate_sets_preserved": singleton_ok and indeterminate_ok,
        "strictly_dominated_candidates_have_named_witnesses": witness_ok,
        "multiple_candidate_frontier_preserved": multiple_ok,
        "all_inadmissible_set_returns_empty_frontier": empty_ok,
        "canonical_frontier_and_matrix_permutation_invariant": permutation_ok and matrix_ok,
        "duplicates_mixed_context_stale_capacity_hidden_tail_overflow_rejected_atomically": rejection_ok,
        "runtime_hardware_execution_selection_policy_safety_denied": authority_ok,
        "package_metadata_abi94": metadata.get("finite_risk_frontier_abi_version") == 94,
        "native_suite_97_of_97": suite.returncode == 0 and count == 97,
    }
    report = {
        "round": 430, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "maximum_candidates": MAX, "native_tests": f"{count}/97",
        "frontier_is_action_selection": False, "inputs_empirically_validated": False,
        "execution_authorized": False, "project_complete": False,
    }
    (R / "data/round-430-finite-risk-frontier.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode:
        print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
