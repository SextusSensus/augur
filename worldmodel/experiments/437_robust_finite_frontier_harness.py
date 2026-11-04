"""Focused logical ABI101 finite ambiguity-aware frontier verifier."""
import ctypes as C
import importlib.util
import itertools
import json
import math
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round437/Release/worldmodel_action_filter.dll"
MAX, Q = 16, 6

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

p = load("r436_for_437", "436_robust_risk_dominance_harness.py")
Context = p.Context

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal", "revision", "count", "quantity", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "frontier", "provenance", "limit_num", "limit_den")]
    _fields_ += [("candidates", C.POINTER(Context) * MAX), ("identities", C.c_uint64 * MAX)]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "valid", "revision", "count",
                 "admissible_count", "frontier_count", "quantity", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "frontier", "provenance", "limit_num", "limit_den", "objective",
                  "constraints", "embodiment", "space", "clock", "alpha_num", "alpha_den", "common_den")]
    _fields_ += [(z, C.c_uint64 * MAX) for z in
                 ("candidate_ids", "context_identities", "witness_ids", "possible_upper")]
    _fields_ += [("admissible", C.c_uint32 * MAX), ("on_frontier", C.c_uint32 * MAX),
                 ("relation", C.c_uint8 * (MAX * MAX))]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "valid", "proposal", "count",
                 "admissible_count", "frontier_count", "runtime", "hardware", "execution",
                 "selection", "ranking", "policy", "safety")]
    _fields_ += [("frontier", C.c_uint64)]

def invoke(lib, candidates, limit=(1, 2), mutate=None):
    req = Req(); req.size, req.abi, req.proposal, req.revision = C.sizeof(Req), 101, 1, 1
    req.count, req.quantity = len(candidates), 6
    req.evidence, req.frontier, req.provenance = 43701, 43702, 43703
    req.limit_num, req.limit_den = limit
    for i, candidate in enumerate(candidates[:MAX]):
        req.candidates[i] = C.pointer(candidate); req.identities[i] = p.identity(lib, candidate)
    if mutate: mutate(req)
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_construct_robust_finite_frontier(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(x): return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]
def clone(c): return Context.from_buffer_copy(bytes(c))
def selected(cert, field): return [cert.candidate_ids[i] for i in range(cert.count) if field[i]]

def main():
    lib = C.CDLL(str(DLL)); lib.wm_construct_robust_finite_frontier.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = p.r435.parents(lib)
    base_call = p.r435.call(lib, expectation, chance, cvar, tree); assert base_call[0] == 0
    base = base_call[1]
    make = lambda serial, expected, risk, possible=0, lower=0: p.candidate(
        base, serial, expected, risk, possible, lower)
    best = make(1, (.10, .20), (.20, .30), 4)
    worse = make(2, (.50, .60), (.70, .80), 6)
    worst = make(3, (.80, .90), (.90, 1.0), 8)
    crossed = make(4, (.50, .60), (.10, .15), 5)
    overlap = make(5, (.15, .40), (.25, .50), 3)
    inadmissible = make(6, (.01, .02), (.02, .03), 12, 8)
    inadmissible2 = make(7, (.70, .80), (.80, .90), 11)

    singleton = invoke(lib, [best])
    singleton_ok = singleton[0] == 0 and selected(singleton[1], singleton[1].on_frontier) == [best.candidate]
    total = invoke(lib, [worst, best, worse])
    total_ok = (total[0] == 0 and selected(total[1], total[1].on_frontier) == [best.candidate] and
                all(total[1].witness_ids[i] == best.candidate for i in range(1, total[1].count)))
    partial = invoke(lib, [worst, crossed, best, overlap])
    partial_ok = set(selected(partial[1], partial[1].on_frontier)) == {best.candidate, crossed.candidate, overlap.candidate}
    empty = invoke(lib, [inadmissible, inadmissible2])
    empty_ok = empty[0] == 0 and empty[1].status == 2 and empty[1].admissible_count == empty[1].frontier_count == 0
    mixed = invoke(lib, [best, inadmissible, worse])
    mixed_ok = (mixed[0] == 0 and mixed[1].admissible_count == 2 and
                selected(mixed[1], mixed[1].on_frontier) == [best.candidate])

    baseline = invoke(lib, [best, worse, worst, crossed, overlap])
    permutations = ([overlap, crossed, worst, best, worse], [worse, best, overlap, worst, crossed],
                    [worst, overlap, worse, crossed, best])
    permutation_ok = baseline[0] == 0 and all(bytes(invoke(lib, order)[1]) == bytes(baseline[1]) for order in permutations)
    pairwise_ok = True
    ordered = sorted([best, worse, worst, crossed, overlap], key=lambda c: c.candidate)
    for i, j in itertools.combinations(range(len(ordered)), 2):
        pair = p.call(lib, ordered[i], ordered[j])
        pairwise_ok &= pair[0] == 0 and baseline[1].relation[i * MAX + j] == pair[1].status
        pairwise_ok &= baseline[1].relation[j * MAX + i] in ({1: 2, 2: 1, 4: 5, 5: 4}.get(pair[1].status, pair[1].status),)
    identity_ok = all(baseline[1].context_identities[i] == p.identity(lib, ordered[i]) for i in range(len(ordered)))

    bad = [invoke(lib, [best, best])]
    duplicate_tree = clone(worse); duplicate_tree.tree = best.tree
    duplicate_context = clone(worse); duplicate_context.context = best.context
    bad.extend([invoke(lib, [best, duplicate_tree]), invoke(lib, [best, duplicate_context])])
    for field in ("objective", "constraints", "embodiment", "space", "clock", "alpha_num", "alpha_den", "common_den"):
        x = clone(worse); setattr(x, field, getattr(x, field) + 1); bad.append(invoke(lib, [best, x]))
    stale = invoke(lib, [best, worse], mutate=lambda r: r.identities.__setitem__(1, r.identities[1] + 1)); bad.append(stale)
    nonfinite = clone(worse); nonfinite.cvar_upper = math.nan; bad.append(invoke(lib, [best, nonfinite]))
    reversed_interval = clone(worse); reversed_interval.expected_lower = 2.; reversed_interval.expected_upper = 1.; bad.append(invoke(lib, [best, reversed_interval]))
    bad.append(invoke(lib, [], mutate=lambda r: setattr(r, "count", 17)))
    bad.append(invoke(lib, [best], mutate=lambda r: (r.candidates.__setitem__(1, C.pointer(worse)), r.identities.__setitem__(1, p.identity(lib, worse)))))
    maximum = (1 << 64) - 1
    oa = p.candidate(base, 20, (.1, .2), (.2, .3), maximum - 1, denominator=maximum)
    ob = p.candidate(base, 21, (.5, .6), (.7, .8), maximum - 2, denominator=maximum)
    bad.append(invoke(lib, [oa, ob], (maximum - 1, maximum)))
    refusal_ok = all(rejected(x) for x in bad)

    authority = not any((baseline[2].runtime, baseline[2].hardware, baseline[2].execution,
                         baseline[2].selection, baseline[2].ranking, baseline[2].policy, baseline[2].safety))
    metadata = json.loads((R / "build-round437/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round437"), "-C", "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "singleton_total_partial_empty_and_mixed_frontiers": singleton_ok and total_ok and partial_ok and empty_ok and mixed_ok,
        "canonical_output_is_permutation_invariant": permutation_ok,
        "every_relation_matches_abi100_and_identities_are_exact": pairwise_ok and identity_ok,
        "duplicates_mixed_stale_counts_hidden_tail_nonfinite_overflow_reject_atomically": refusal_ok,
        "selection_ranking_policy_runtime_hardware_safety_execution_denied": authority,
        "package_metadata_abi101": metadata.get("package_version") == "1.1.0" and metadata.get("robust_finite_frontier_abi_version") == 101,
        "native_suite_104_of_104": suite.returncode == 0 and count == 104,
    }
    report = {"round": 437, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "maximum_candidates": MAX, "frontier_is_action_selection": False,
              "native_tests": f"{count}/104", "execution_authorized": False, "project_complete": False}
    (R / "data/round-437-robust-finite-frontier.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
