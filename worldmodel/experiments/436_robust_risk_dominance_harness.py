"""Focused logical ABI100 ambiguity-aware minimax comparison verifier."""
import ctypes as C
import importlib.util
import json
import math
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round436/Release/worldmodel_action_filter.dll"
Q = 6

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

r435 = load("r435_for_436", "435_robust_candidate_risk_context_harness.py")
Context = r435.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal", "revision", "quantity", "reserved")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "comparison", "provenance", "limit_num", "limit_den",
                  "a_identity", "b_identity")]
    _fields_ += [("a", C.POINTER(Context)), ("b", C.POINTER(Context))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "revision", "quantity",
                 "a_admissible", "b_admissible")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "comparison", "provenance", "limit_num", "limit_den",
                  "objective", "constraints", "embodiment", "space", "clock",
                  "alpha_num", "alpha_den", "a_candidate", "b_candidate", "a_tree",
                  "b_tree", "a_identity", "b_identity", "a_possible", "b_possible",
                  "common_den")]
    _fields_ += [(z, C.c_double) for z in
                 ("a_expected_lower", "a_expected_upper", "b_expected_lower",
                  "b_expected_upper", "a_cvar_lower", "a_cvar_upper", "b_cvar_lower",
                  "b_cvar_upper")]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "proposal", "runtime", "hardware",
                 "execution", "selection", "ranking", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in ("comparison", "a_candidate", "b_candidate")]

def identity(lib, value): return r435.identity(lib, value)

def candidate(base, serial, expected, cvar, possible, possible_lower=0, denominator=20):
    c = Context.from_buffer_copy(bytes(base))
    c.context = 10000 + serial; c.candidate = 20000 + serial; c.tree = 30000 + serial
    c.tree_identity = 40000 + serial
    c.expected_lower, c.expected_upper = expected
    c.cvar_lower, c.cvar_upper = cvar
    c.common_den = denominator
    for q in range(Q):
        c.certain_lower[q] = c.certain_upper[q] = 0
        c.possible_lower[q] = 0; c.possible_upper[q] = 0
    c.possible_lower[5] = possible_lower; c.possible_upper[5] = possible
    return c

def call(lib, a, b, limit=(1, 2), identities=None, quantity=6):
    ids = identities or (identity(lib, a), identity(lib, b))
    req = Req(C.sizeof(Req), 100, 1, 1, quantity, 0, 43601, 43602, 43603,
              limit[0], limit[1], ids[0], ids[1], C.pointer(a), C.pointer(b))
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_compare_robust_candidate_risks(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def main():
    lib = C.CDLL(str(DLL)); lib.wm_compare_robust_candidate_risks.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = r435.parents(lib)
    base_result = r435.call(lib, expectation, chance, cvar, tree)
    assert base_result[0] == 0
    base = base_result[1]
    a = candidate(base, 1, (.10, .20), (.20, .30), 8)
    b = candidate(base, 2, (.50, .60), (.70, .80), 10)
    ab, ba = call(lib, a, b), call(lib, b, a)
    dominance = ab[0] == ba[0] == 0 and ab[1].status == 1 and ba[1].status == 2
    antisymmetry = (ab[1].a_identity == ba[1].b_identity and
                    ab[1].b_identity == ba[1].a_identity and
                    ab[1].a_possible == ba[1].b_possible)

    overlap = candidate(base, 3, (.15, .55), (.25, .75), 0)
    crossed = candidate(base, 4, (.05, .15), (.75, .85), 0)
    tie = candidate(base, 5, (.10, .20), (.20, .30), 0)
    indeterminate = (call(lib, a, overlap)[1].status == 3 and
                     call(lib, a, crossed)[1].status == 3 and
                     call(lib, a, tie)[1].status == 3)

    inadmissible = candidate(base, 6, (.90, 1.0), (.90, 1.0), 12, 8)
    exact = candidate(base, 7, (.90, 1.0), (.90, 1.0), 10)
    chance_cases = [call(lib, inadmissible, a)[1].status,
                    call(lib, a, inadmissible)[1].status,
                    call(lib, inadmissible, candidate(base, 8, (.9, 1.), (.9, 1.), 11))[1].status]
    robust_chance = chance_cases == [4, 5, 6] and call(lib, exact, a)[1].a_admissible == 1
    nominal_vs_robust = (inadmissible.possible_lower[5] * 2 <= inadmissible.common_den and
                         inadmissible.possible_upper[5] * 2 > inadmissible.common_den and
                         call(lib, inadmissible, a)[1].a_admissible == 0)

    bad = []
    for field in ("objective", "constraints", "embodiment", "space", "clock",
                  "alpha_num", "alpha_den", "common_den"):
        x = Context.from_buffer_copy(bytes(b)); setattr(x, field, getattr(x, field) + 1)
        bad.append(call(lib, a, x))
    duplicate_candidate = Context.from_buffer_copy(bytes(b)); duplicate_candidate.candidate = a.candidate
    duplicate_tree = Context.from_buffer_copy(bytes(b)); duplicate_tree.tree = a.tree
    bad.extend([call(lib, a, duplicate_candidate), call(lib, a, duplicate_tree),
                call(lib, a, b, identities=(identity(lib, a) + 1, identity(lib, b)))])
    nonfinite = Context.from_buffer_copy(bytes(b)); nonfinite.cvar_upper = math.inf
    reversed_interval = Context.from_buffer_copy(bytes(b)); reversed_interval.expected_lower = 2.; reversed_interval.expected_upper = 1.
    bad.extend([call(lib, a, nonfinite), call(lib, a, reversed_interval)])
    maximum = (1 << 64) - 1
    overflow_a = candidate(base, 20, (.1, .2), (.2, .3), maximum - 1, denominator=maximum)
    overflow_b = candidate(base, 21, (.5, .6), (.7, .8), maximum - 2, denominator=maximum)
    bad.append(call(lib, overflow_a, overflow_b, limit=(maximum - 1, maximum)))
    atomic = all(rejected(x) for x in bad)

    repeat = call(lib, a, b)
    deterministic = bytes(ab[1]) == bytes(repeat[1]) and bytes(ab[2]) == bytes(repeat[2])
    authority = not any((ab[2].runtime, ab[2].hardware, ab[2].execution, ab[2].selection,
                         ab[2].ranking, ab[2].policy, ab[2].safety))
    metadata = json.loads((R / "build-round436/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round436"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "strict_robust_dominance_and_swap_antisymmetry": dominance and antisymmetry,
        "overlap_crossed_and_tie_are_indeterminate": indeterminate,
        "exact_robust_chance_boundary_and_all_inadmissible_statuses": robust_chance,
        "nominally_admissible_but_ambiguity_robustly_inadmissible_abstains": nominal_vs_robust,
        "mixed_duplicate_stale_nonfinite_reversed_overflow_rejected_atomically": atomic,
        "deterministic_receipt_and_all_authorities_denied": deterministic and authority,
        "package_metadata_abi100": metadata.get("package_version") == "1.0.0" and metadata.get("robust_risk_dominance_abi_version") == 100,
        "native_suite_103_of_103": suite.returncode == 0 and count == 103,
    }
    report = {"round": 436, "result": "PASS" if all(gates.values()) else "FAIL",
              "gates": gates, "dominance_rule": "strict upper(A) < lower(B) for expectation and CVaR",
              "chance_rule": "possible_upper/common_den <= declared exact limit",
              "native_tests": f"{count}/103", "proposal_only": True,
              "execution_authorized": False, "project_complete": False}
    (R / "data/round-436-robust-risk-dominance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
