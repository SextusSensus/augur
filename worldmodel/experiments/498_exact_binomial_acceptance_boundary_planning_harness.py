"""Focused ABI162 prospective exact acceptance-boundary verifier."""
import ctypes as C
import json
import math
import pathlib
import subprocess
from fractions import Fraction

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round498/Release/worldmodel_action_filter.dll"
ROWS = 16
LIMBS = 136


class Big(C.Structure):
    _fields_ = [("count", C.c_uint32), ("reserved0", C.c_uint32),
                ("limbs", C.c_uint32 * LIMBS)]


class Plan(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "role", "count", "direction",
                 "equality", "reserved0", "reserved1", "reserved2", "reserved3")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "plan_id", "provenance", "seal", "floor_num", "floor_den",
                  "delta_num", "delta_den")]
    _fields_ += [("trials", C.c_uint32 * ROWS)]


class Row(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("index", "trials", "attainable", "minimum_covered", "passing_computed",
                 "predecessor_defined", "predecessor_computed", "minimality")]
    _fields_ += [("passing_num", Big), ("passing_den", Big),
                 ("predecessor_num", Big), ("predecessor_den", Big)]


class Req(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "limbs", "reserved0", "reserved1",
                 "reserved2")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "evaluation_id", "provenance", "expected_plan")]
    _fields_ += [("plan", C.POINTER(Plan))]


CERT_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "revision", "reason",
    "row_count", "attainable_count", "unattainable_count", "limbs", "exact", "every_row",
    "every_minimal", "finite_boundaries", "observed_consumed", "achieved_coverage", "power",
    "bernoulli", "independence", "iid", "representative", "future", "transport", "causal",
    "model_truth", "objective", "safety", "controller", "runtime", "hardware", "execution",
    "policy", "safety_authorized", "reserved0", "reserved1")


class Cert(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in CERT_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "evaluation_id", "provenance", "plan_identity", "plan_id", "seal",
                  "floor_num", "floor_den", "delta_num", "delta_den")]
    _fields_ += [("rows", Row * ROWS)]


SUMMARY_U32 = (
    "size", "abi", "status", "accepted", "complete", "abstained", "proposal", "reason",
    "row_count", "attainable_count", "unattainable_count", "exact", "every_row",
    "every_minimal", "finite_boundaries", "observed_consumed", "achieved_coverage", "power",
    "execution")


class Summary(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in SUMMARY_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evaluation_id", "plan_id", "floor_num", "floor_den", "delta_num", "delta_den")]


def integer(value):
    return sum(int(value.limbs[index]) << (32 * index) for index in range(value.count))


def identity(lib, value):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def make_plan(trials=(1, 2, 4), floor=(1, 2), delta=(1, 2)):
    plan = Plan(C.sizeof(Plan), 162, 1, 1, 1, len(trials), 1, 1, 0, 0, 0, 0,
                49810, 49811, 49812, 49813, floor[0], floor[1], delta[0], delta[1])
    for index, count in enumerate(trials):
        plan.trials[index] = count
    return plan


def invoke(lib, trials=(1, 2, 4), floor=(1, 2), delta=(1, 2), limbs=0, mutate=None):
    plan = make_plan(trials, floor, delta)
    request = Req(C.sizeof(Req), 162, 1, 1, limbs, 0, 0, 0, 49801, 49802, 49803,
                  identity(lib, plan), C.pointer(plan))
    output, summary = Cert(), Summary()
    C.memset(C.byref(output), 0xA5, C.sizeof(output))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(output), bytes(summary)
    if mutate:
        mutate(request, plan)
    result = lib.wm_plan_exact_binomial_acceptance_boundaries(
        C.byref(request), C.byref(output), C.byref(summary))
    return result, output, summary, before, request, plan


def rejected(call):
    return call[0] != 0 and bytes(call[1]) == call[3][0] and bytes(call[2]) == call[3][1]


def tail(covered, trials, floor):
    return sum(Fraction(math.comb(trials, value) * floor.numerator ** value *
                        (floor.denominator - floor.numerator) ** (trials - value),
                        floor.denominator ** trials)
               for value in range(covered, trials + 1))


def oracle(trials, floor, delta):
    rows = []
    for count in trials:
        boundary = next((covered for covered in range(count + 1)
                         if tail(covered, count, floor) <= delta), None)
        rows.append(None if boundary is None else
                    (boundary, tail(boundary, count, floor), tail(boundary - 1, count, floor)))
    return rows


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_plan_exact_binomial_acceptance_boundaries.restype = C.c_uint32
    good = invoke(lib)
    certificate = good[1]
    expected = oracle((1, 2, 4), Fraction(1, 2), Fraction(1, 2))
    actual = []
    for row in certificate.rows[:3]:
        passing = Fraction(integer(row.passing_num), integer(row.passing_den))
        predecessor = Fraction(integer(row.predecessor_num), integer(row.predecessor_den))
        actual.append((row.minimum_covered, passing, predecessor))
    exact = (good[0] == 0 and certificate.complete and certificate.finite_boundaries and
             certificate.attainable_count == 3 and certificate.unattainable_count == 0 and
             actual == expected and [row.minimum_covered for row in certificate.rows[:3]] == [1, 2, 3] and
             all(row.minimality and row.passing_computed and row.predecessor_computed
                 for row in certificate.rows[:3]))

    unattainable = invoke(lib, trials=(1,), floor=(3, 4), delta=(1, 2))
    capacity = invoke(lib, trials=(2,), floor=(2147483647, 4294967295), delta=(1, 2), limbs=1)
    abstention_gate = (unattainable[0] == capacity[0] == 0 and
                       unattainable[1].abstained and capacity[1].abstained and
                       [unattainable[1].reason, capacity[1].reason] == [1, 2])

    bad = [
        invoke(lib, trials=(1, 1)),
        invoke(lib, trials=(2, 1)),
        invoke(lib, mutate=lambda q, p: setattr(p, "role", 0)),
        invoke(lib, mutate=lambda q, p: setattr(q, "expected_plan", q.expected_plan + 1)),
        invoke(lib, mutate=lambda q, p: setattr(q, "reserved0", 1)),
        invoke(lib, floor=(2, 4)),
        invoke(lib, mutate=lambda q, p: setattr(p, "direction", 2)),
        invoke(lib, mutate=lambda q, p: p.trials.__setitem__(3, 9)),
    ]
    refusal = all(rejected(call) for call in bad)
    request = good[4]
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before = bytes(shared)
    alias_result = lib.wm_plan_exact_binomial_acceptance_boundaries(
        C.byref(request), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias = alias_result == 7 and bytes(shared) == before
    deterministic = bytes(certificate) == bytes(invoke(lib)[1])
    prospective_schema = not any(name in {field[0] for field in Plan._fields_}
                                 for name in ("covered_count", "observed_successes", "outcomes"))
    authority = prospective_schema and not any(getattr(certificate, name) for name in
        ("observed_consumed", "achieved_coverage", "power", "bernoulli", "independence", "iid",
         "representative", "future", "transport", "causal", "model_truth", "objective", "safety",
         "controller", "runtime", "hardware", "execution", "policy", "safety_authorized"))
    metadata = json.loads((R / "build-round498/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round498"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    passed = suite.stdout.count("   Passed")
    gates = {
        "floor_delta_schedule_role_and_seal_content_bound": bool(certificate.plan_identity and certificate.seal),
        "exact_minimal_boundaries_and_predecessor_failures": exact,
        "all_unattainable_and_capacity_abstentions_distinct": abstention_gate,
        "duplicates_order_role_identity_reserved_canonical_direction_hidden_and_alias_reject": refusal and alias,
        "byte_deterministic": deterministic,
        "prospective_schema_achieved_coverage_power_sampling_future_transport_causality_safety_authority_denied": authority,
        "package_metadata_abi162": metadata.get("package_version") == "1.62.0" and
            metadata.get("exact_binomial_acceptance_boundary_planning_abi_version") == 162,
        "native_suite_165_of_165": suite.returncode == 0 and passed == 165,
    }
    report = {
        "round": 498,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "floor": "1/2",
        "delta": "1/2",
        "trial_schedule": [1, 2, 4],
        "minimum_covered_counts": [1, 2, 3],
        "passing_tails": ["1/2", "1/4", "5/16"],
        "failing_predecessor_tails": ["1", "3/4", "11/16"],
        "abstention_diagnostics": [[unattainable[0], unattainable[1].reason],
                                    [capacity[0], capacity[1].reason]],
        "refusal_codes": [call[0] for call in bad] + [alias_result],
        "native_tests": f"{passed}/165",
        "claim_boundary": "prospective exact finite-plan acceptance boundaries only; achieved coverage, power, sampling assumptions, future coverage, transport, causality, safety, and execution remain unproven and unauthorized",
        "execution_authorized": False,
        "project_complete": False,
    }
    (R / "data/round-498-exact-binomial-acceptance-boundary-planning.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
