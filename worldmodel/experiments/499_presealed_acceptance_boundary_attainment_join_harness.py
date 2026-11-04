"""Focused ABI163 presealed boundary-attainment join verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess
from fractions import Fraction

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round499/Release/worldmodel_action_filter.dll"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m498 = load("r498_for_499", "498_exact_binomial_acceptance_boundary_planning_harness.py")
m494 = load("r494_for_499", "494_independent_interventional_coverage_replication_audit_harness.py")
Plan, PlanningCert, PlanningSummary, Big = m498.Plan, m498.Cert, m498.Summary, m498.Big
Rep, RepSummary = m494.Cert, m494.Summary


class Req(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "plan_row", "rep_stratum", "limbs",
                 "reserved0", "reserved1", "reserved2")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "join_id", "provenance", "seal", "expected_plan",
                  "expected_planning", "expected_planning_summary", "expected_rep",
                  "expected_rep_summary")]
    _fields_ += [("plan", C.POINTER(Plan)), ("planning", C.POINTER(PlanningCert)),
                 ("planning_summary", C.POINTER(PlanningSummary)), ("rep", C.POINTER(Rep)),
                 ("rep_summary", C.POINTER(RepSummary))]


CERT_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "revision", "reason",
    "plan_row", "rep_stratum", "planned_trials", "minimum_covered", "observed_trials",
    "observed_covered", "trial_match", "attained", "tail_computed", "test_passed", "agree",
    "valid_positive", "valid_negative", "exact", "training_success", "checkpoint_quality",
    "bernoulli", "independence", "iid", "representative", "future", "transport", "causal",
    "model_truth", "objective", "safety", "controller", "runtime", "hardware", "execution",
    "policy", "safety_authorized", "reserved0", "reserved1")


class Cert(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in CERT_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "join_id", "provenance", "seal", "plan_identity", "plan_id",
                  "planning_identity", "planning_id", "planning_summary_identity", "rep_identity",
                  "rep_id", "rep_summary_identity", "floor_num", "floor_den", "delta_num",
                  "delta_den")]
    _fields_ += [("tail_num", Big), ("tail_den", Big)]


SUMMARY_U32 = (
    "size", "abi", "status", "accepted", "complete", "abstained", "proposal", "reason",
    "plan_row", "rep_stratum", "planned_trials", "minimum_covered", "observed_trials",
    "observed_covered", "trial_match", "attained", "test_passed", "agree", "valid_positive",
    "valid_negative", "exact", "execution")


class Summary(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in SUMMARY_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("join_id", "plan_id", "planning_id", "rep_id", "floor_num", "floor_den",
                  "delta_num", "delta_den")]


def clone(value):
    return type(value).from_buffer_copy(bytes(value))


def identity(lib, value):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def integer(value):
    return sum(int(value.limbs[index]) << (32 * index) for index in range(value.count))


def planning(lib, trials=(1, 2, 4), floor=(1, 2), delta=(1, 2)):
    call = m498.invoke(lib, trials=trials, floor=floor, delta=delta)
    assert call[0] == 0
    return call[5], call[1], call[2]


def replication(lib, negative=False, floor=(1, 2), single=False):
    if single:
        base, base_summary = m494.seed(lib)
        certificates, summaries, rows = [], [], []
        for index in range(3):
            certificate, summary = m494.coverage(
                lib, base, base_summary, index, all_covered=index > 0)
            certificates.append(certificate)
            summaries.append(summary)
            rows.append(m494.Batch(
                1, 0, 0, 0, 49410 + index, 1 + index, 49420 + index,
                49430 + index, 49440 + index, 49450 + index, 49460 + index,
                49470 + index * 10, 49471 + index * 10, 49472 + index * 10,
                identity(lib, certificate), C.pointer(certificates[index]),
                C.pointer(summaries[index])))
    elif not negative:
        certificates, summaries, rows = m494.batches(lib)
    else:
        base, base_summary = m494.seed(lib)
        c0, s0 = m494.coverage(lib, base, base_summary, 0)
        c1, s1 = m494.coverage(lib, base, base_summary, 1, all_covered=False)
        certificates, summaries = [c0, c1], [s0, s1]
        rows = []
        for index in range(2):
            rows.append(m494.Batch(1, 0, 0, 0, 49410 + index, 1 + index, 49420 + index,
                                   49430 + index, 49440 + index, 49450 + index, 49460 + index,
                                   49470 + index * 10, 49471 + index * 10, 49472 + index * 10,
                                   identity(lib, certificates[index]), C.pointer(certificates[index]),
                                   C.pointer(summaries[index])))
    call = m494.invoke(lib, rows, minb=2, mins=2, floor=floor)
    assert call[0] == 0 and call[1].audited
    return call[1], call[2]


def invoke(lib, plan_bundle, rep_bundle, plan_row=2, rep_stratum=0, limbs=0, mutate=None):
    plan, planning_cert, planning_summary = [clone(value) for value in plan_bundle]
    rep, rep_summary = [clone(value) for value in rep_bundle]
    request = Req(C.sizeof(Req), 163, 1, 1, plan_row, rep_stratum, limbs, 0, 0, 0,
                  49901, 49902, 49903, 49904, identity(lib, plan), identity(lib, planning_cert),
                  identity(lib, planning_summary), identity(lib, rep), identity(lib, rep_summary),
                  C.pointer(plan), C.pointer(planning_cert), C.pointer(planning_summary),
                  C.pointer(rep), C.pointer(rep_summary))
    output, summary = Cert(), Summary()
    C.memset(C.byref(output), 0xA5, C.sizeof(output))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(output), bytes(summary)
    if mutate:
        mutate(request, plan, planning_cert, planning_summary, rep, rep_summary)
    result = lib.wm_join_presealed_acceptance_boundary_attainment(
        C.byref(request), C.byref(output), C.byref(summary))
    return result, output, summary, before, request, plan, planning_cert, planning_summary, rep, rep_summary


def rejected(call):
    return call[0] != 0 and bytes(call[1]) == call[3][0] and bytes(call[2]) == call[3][1]


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_plan_exact_binomial_acceptance_boundaries.restype = C.c_uint32
    lib.wm_join_presealed_acceptance_boundary_attainment.restype = C.c_uint32
    plan_bundle = planning(lib)
    positive_rep = replication(lib)
    negative_rep = replication(lib, negative=True)
    positive = invoke(lib, plan_bundle, positive_rep)
    negative = invoke(lib, plan_bundle, negative_rep)
    p, n = positive[1], negative[1]
    positive_exact = (positive[0] == 0 and p.complete and p.valid_positive and p.attained and
                      p.test_passed and p.agree and (p.observed_covered, p.observed_trials) == (3, 4) and
                      Fraction(integer(p.tail_num), integer(p.tail_den)) == Fraction(5, 16))
    negative_exact = (negative[0] == 0 and n.complete and n.valid_negative and not n.attained and
                      not n.test_passed and n.agree and (n.observed_covered, n.observed_trials) == (2, 4) and
                      Fraction(integer(n.tail_num), integer(n.tail_den)) == Fraction(11, 16))

    unavailable_rep = (clone(positive_rep[0]), clone(positive_rep[1]))
    ur, us = unavailable_rep
    ur.status, ur.audited, ur.abstained, ur.reason, ur.finite_audit = 2, 0, 1, 1, 0
    us.status, us.audited, us.abstained, us.reason, us.finite_audit = 2, 0, 1, 1, 0
    unattainable_plan = planning(lib, trials=(1,), floor=(3, 4), delta=(1, 2))
    unattainable_rep = replication(lib, floor=(3, 4))
    huge_floor = (2147483647, 4294967295)
    capacity_plan = planning(lib, trials=(4,), floor=huge_floor, delta=(1, 2))
    capacity_rep = replication(lib, floor=huge_floor)
    abstentions = [
        invoke(lib, unattainable_plan, unattainable_rep, plan_row=0),
        invoke(lib, plan_bundle, unavailable_rep),
        invoke(lib, capacity_plan, capacity_rep, plan_row=0, limbs=1),
    ]
    abstention_gate = (all(call[0] == 0 and call[1].abstained for call in abstentions) and
                       [call[1].reason for call in abstentions] == [1, 2, 3])

    mismatch_rep = replication(lib, single=True)
    bad = [
        invoke(lib, plan_bundle, mismatch_rep),
        invoke(lib, plan_bundle, positive_rep, plan_row=1),
        invoke(lib, plan_bundle, positive_rep, rep_stratum=1),
        invoke(lib, plan_bundle, positive_rep,
               mutate=lambda q, p0, pc, ps, r, rs: setattr(p0, "plan_id", p0.plan_id + 1)),
        invoke(lib, plan_bundle, positive_rep,
               mutate=lambda q, p0, pc, ps, r, rs: setattr(pc, "plan_id", pc.plan_id + 1)),
        invoke(lib, plan_bundle, positive_rep,
               mutate=lambda q, p0, pc, ps, r, rs: setattr(rs, "contribution_count", 99)),
        invoke(lib, plan_bundle, positive_rep,
               mutate=lambda q, p0, pc, ps, r, rs: setattr(q, "reserved0", 1)),
        invoke(lib, plan_bundle, positive_rep,
               mutate=lambda q, p0, pc, ps, r, rs: setattr(q, "expected_rep", q.expected_rep + 1)),
    ]
    refusal = all(rejected(call) for call in bad)
    request = positive[4]
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before = bytes(shared)
    alias_result = lib.wm_join_presealed_acceptance_boundary_attainment(
        C.byref(request), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias = alias_result == 7 and bytes(shared) == before
    deterministic = bytes(p) == bytes(invoke(lib, plan_bundle, positive_rep)[1])
    authority = not any(getattr(p, name) for name in
        ("training_success", "checkpoint_quality", "bernoulli", "independence", "iid",
         "representative", "future", "transport", "causal", "model_truth", "objective", "safety",
         "controller", "runtime", "hardware", "execution", "policy", "safety_authorized"))
    metadata = json.loads((R / "build-round499/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round499"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    passed = suite.stdout.count("   Passed")
    gates = {
        "plan_planning_replication_selections_and_seal_content_bound": bool(
            p.plan_identity and p.planning_identity and p.rep_identity and p.seal),
        "positive_boundary_attainment_exact_tail_reproduced": positive_exact,
        "missed_boundary_preserved_as_valid_negative_exact_tail": negative_exact,
        "three_distinct_accepted_abstentions": abstention_gate,
        "trial_row_stratum_upstream_summary_reserved_identity_and_alias_reject": refusal and alias,
        "byte_deterministic": deterministic,
        "training_checkpoint_sampling_future_transport_causality_safety_authority_denied": authority,
        "package_metadata_abi163": metadata.get("package_version") == "1.63.0" and
            metadata.get("presealed_acceptance_boundary_attainment_join_abi_version") == 163,
        "native_suite_166_of_166": suite.returncode == 0 and passed == 166,
    }
    report = {
        "round": 499,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "planned_boundary": {"trials": 4, "minimum_covered": 3, "floor": "1/2", "delta": "1/2"},
        "positive_fixture": {"observed": "3/4", "exact_tail": "5/16", "attained": True},
        "negative_fixture": {"observed": "2/4", "exact_tail": "11/16", "attained": False,
                             "valid_negative": True},
        "abstention_diagnostics": [[call[0], call[1].reason] for call in abstentions],
        "refusal_codes": [call[0] for call in bad] + [alias_result],
        "native_tests": f"{passed}/166",
        "claim_boundary": "one held-out count pair against one presealed exact boundary only; training success, checkpoint quality, sampling assumptions, future coverage, transport, causality, safety, and execution remain unproven and unauthorized",
        "execution_authorized": False,
        "project_complete": False,
    }
    (R / "data/round-499-presealed-acceptance-boundary-attainment-join.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
