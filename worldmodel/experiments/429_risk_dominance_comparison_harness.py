"""Focused logical ABI93 exact chance-gated risk-dominance verifier."""
import ctypes as C
import importlib.util
import json
import math
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round429/Release/worldmodel_action_filter.dll"

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

ctx = load("r428_for_429", "428_candidate_risk_context_harness.py")
riskmod = ctx.c
aggmod = riskmod.e

class Bundle(C.Structure):
    _fields_ = [("context", C.POINTER(ctx.Cert)), ("risk", C.POINTER(riskmod.Cert)),
                ("aggregation", C.POINTER(aggmod.Cert))]

class Req(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "proposal", "revision", "chance_kind", "reserved")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "comparison", "provenance", "limit_num", "limit_den")]
    _fields_ += [("a", Bundle), ("b", Bundle)]

class Cert(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "accepted", "status", "revision", "chance_kind",
                 "a_admissible", "b_admissible")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "comparison", "provenance", "limit_num", "limit_den",
                  "objective", "constraints", "embodiment", "space", "clock",
                  "alpha_num", "alpha_den", "a_candidate", "b_candidate",
                  "a_context_identity", "b_context_identity", "a_possible",
                  "b_possible", "common_den")]
    _fields_ += [(x, C.c_double) for x in
                 ("a_expected_lower", "a_expected_upper", "b_expected_lower",
                  "b_expected_upper", "a_cvar_lower", "a_cvar_upper",
                  "b_cvar_lower", "b_cvar_upper")]

class Summary(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "status", "accepted", "proposal", "runtime",
                 "hardware", "execution", "policy", "safety")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("comparison", "a_candidate", "b_candidate")]

def clone(kind, value):
    return kind.from_buffer_copy(bytes(value))

def make_candidate(lib, base_context, base_risk, base_agg, serial,
                   expected=(0.1, 0.2), cvar=(0.2, 0.3), possible=0):
    aggregation = clone(aggmod.Cert, base_agg)
    aggregation.aggregation += serial
    aggregation.tree += serial
    aggregation.expected_lowers[5], aggregation.expected_uppers[5] = expected
    aggregation.possible_nums[2] = possible
    aggregation.certain_nums[2] = min(aggregation.certain_nums[2], possible)
    risk = clone(riskmod.Cert, base_risk)
    risk.risk += serial
    risk.aggregation = aggregation.aggregation
    risk.tree = aggregation.tree
    risk.aggregation_identity = aggmod.identity(lib, aggregation)
    risk.expected_lower, risk.expected_upper = expected
    risk.cvar_lower, risk.cvar_upper = cvar
    context = clone(ctx.Cert, base_context)
    context.context += serial
    context.risk = risk.risk
    context.risk_identity = aggmod.identity(lib, risk)
    context.tree = risk.tree
    context.tree_identity += serial
    context.candidate += serial
    context.expected_lower, context.expected_upper = expected
    context.cvar_lower, context.cvar_upper = cvar
    return context, risk, aggregation

def call(lib, a, b, limit=(1, 2), kind=3, mutate=None):
    request = Req(C.sizeof(Req), 93, 1, 1, kind, 0, 429, 9301, 9302,
                  limit[0], limit[1],
                  Bundle(C.pointer(a[0]), C.pointer(a[1]), C.pointer(a[2])),
                  Bundle(C.pointer(b[0]), C.pointer(b[1]), C.pointer(b[2])))
    if mutate:
        mutate(request)
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc = lib.wm_compare_candidate_risks(C.byref(request), C.byref(certificate), C.byref(summary))
    return rc, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_compare_candidate_risks.restype = C.c_uint32
    base_risk, tree, keep = ctx.parents(lib)
    base_context_result = ctx.call(lib, base_risk, tree)
    assert base_context_result[0] == 0
    base_context = base_context_result[1]
    base_agg = keep[2]

    a = make_candidate(lib, base_context, base_risk, base_agg, 101,
                       (0.1, 0.2), (0.2, 0.3), 0)
    b = make_candidate(lib, base_context, base_risk, base_agg, 202,
                       (0.5, 0.6), (0.7, 0.8), 0)
    dominant = call(lib, a, b)
    reverse = call(lib, b, a)
    strict_and_antisymmetric = (dominant[0] == reverse[0] == 0 and
                                dominant[1].status == 1 and reverse[1].status == 2)

    overlap = make_candidate(lib, base_context, base_risk, base_agg, 303,
                             (0.15, 0.4), (0.25, 0.5), 0)
    crossed = make_candidate(lib, base_context, base_risk, base_agg, 404,
                             (0.5, 0.6), (0.1, 0.15), 0)
    tied = make_candidate(lib, base_context, base_risk, base_agg, 505,
                          (0.1, 0.2), (0.2, 0.3), 200)
    indeterminate = (call(lib, a, overlap)[1].status == 3 and
                     call(lib, a, crossed)[1].status == 3 and
                     call(lib, a, tied)[1].status == 3)
    threshold_equality = call(lib, tied, b)[1].a_admissible == 1

    inadmissible = make_candidate(lib, base_context, base_risk, base_agg, 606,
                                  (0.01, 0.02), (0.02, 0.03), 240)
    chance_a = call(lib, inadmissible, b)
    chance_b = call(lib, b, inadmissible)
    chance_both = call(lib, inadmissible,
                       make_candidate(lib, base_context, base_risk, base_agg, 707,
                                      (0.8, 0.9), (0.9, 1.0), 240))
    chance_gate = (chance_a[1].status == 4 and chance_b[1].status == 5 and
                   chance_both[1].status == 6)

    bad = []
    for field in ("objective", "constraints", "embodiment", "space", "clock",
                  "alpha_num", "alpha_den"):
        altered = tuple(clone(type(x), x) for x in b)
        setattr(altered[0], field, getattr(altered[0], field) + 1)
        bad.append(call(lib, a, altered))
    bad.append(call(lib, a, a))
    stale = tuple(clone(type(x), x) for x in b)
    stale[0].expected_lower += 0.01
    bad.append(call(lib, a, stale))
    unauthorized = tuple(clone(type(x), x) for x in b)
    unauthorized[1].accepted = 0
    bad.append(call(lib, a, unauthorized))
    nonfinite = tuple(clone(type(x), x) for x in b)
    nonfinite[1].cvar_lower = math.nan
    nonfinite[0].risk_identity = aggmod.identity(lib, nonfinite[1])
    bad.append(call(lib, a, nonfinite))
    overflow_a = make_candidate(lib, base_context, base_risk, base_agg, 808,
                                (0.1, 0.2), (0.2, 0.3), 2**64 - 1)
    overflow_b = make_candidate(lib, base_context, base_risk, base_agg, 909,
                                (0.5, 0.6), (0.7, 0.8), 2**64 - 1)
    for candidate in (overflow_a, overflow_b):
        candidate[2].common_den = 2**64 - 1
        candidate[1].aggregation_identity = aggmod.identity(lib, candidate[2])
        candidate[0].risk_identity = aggmod.identity(lib, candidate[1])
    bad.append(call(lib, overflow_a, overflow_b, (2**64 - 2, 2**64 - 1)))
    bad.append(call(lib, a, b, mutate=lambda request: setattr(request, "reserved", 1)))
    rejection = all(rejected_atomically(result) for result in bad)

    authority = not any((dominant[2].runtime, dominant[2].hardware,
                         dominant[2].execution, dominant[2].policy, dominant[2].safety))
    repeat = bytes(dominant[1]) == bytes(call(lib, a, b)[1])
    metadata = json.loads((R / "build-round429/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round429"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "strict_two_criterion_dominance_and_swap_antisymmetry": strict_and_antisymmetric,
        "overlap_crossing_and_exact_tie_indeterminate": indeterminate,
        "exact_chance_threshold_equality_admissible": threshold_equality,
        "chance_inadmissibility_precedes_loss_preference": chance_gate,
        "mismatch_stale_nonfinite_overflow_unauthorized_rejected_atomically": rejection,
        "deterministic_receipt": repeat,
        "runtime_hardware_execution_policy_safety_denied": authority,
        "package_metadata_abi93": metadata.get("risk_dominance_comparison_abi_version") == 93,
        "native_suite_96_of_96": suite.returncode == 0 and count == 96,
    }
    report = {
        "round": 429, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "comparison_statuses": {"a_dominates": 1, "b_dominates": 2,
                                "indeterminate": 3, "a_inadmissible": 4,
                                "b_inadmissible": 5, "both_inadmissible": 6},
        "chance_limit": "1/2", "native_tests": f"{count}/96",
        "inputs_empirically_validated": False, "execution_authorized": False,
        "project_complete": False,
    }
    (R / "data/round-429-risk-dominance-comparison.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode:
        print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
