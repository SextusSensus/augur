"""Focused ABI165 factorial benchmark-coverage verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round501/Release/worldmodel_action_filter.dll"
MAX = 16


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m500 = load("r500_for_501", "500_presealed_multi_endpoint_acceptance_suite_audit_harness.py")


class Design(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in
                ("size", "abi", "proposal", "revision", "role", "task_count", "regime_count",
                 "embodiment_count", "reserved0", "reserved1", "reserved2", "reserved3")]
    _fields_ += [(n, C.c_uint64) for n in ("evidence", "design_id", "provenance", "seal")]
    _fields_ += [("task_ids", C.c_uint64 * MAX), ("regime_ids", C.c_uint64 * MAX),
                 ("embodiment_ids", C.c_uint64 * MAX)]


class Req(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in
                ("size", "abi", "proposal", "revision", "capacity", "reserved0", "reserved1", "reserved2")]
    _fields_ += [(n, C.c_uint64) for n in
                 ("evidence", "audit_id", "provenance", "expected_design", "expected_manifest",
                  "expected_suite_cert", "expected_suite_summary")]
    _fields_ += [("design", C.POINTER(Design)), ("manifest", C.POINTER(m500.Manifest)),
                 ("suite_cert", C.POINTER(m500.Cert)), ("suite_summary", C.POINTER(m500.Summary))]


class Cell(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in
                ("index", "task_index", "regime_index", "embodiment_index", "positive", "negative",
                 "reserved0", "reserved1")]
    _fields_ += [(n, C.c_uint64) for n in ("endpoint_id", "task_id", "regime_id", "embodiment_id")]


CERT_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "revision", "reason",
    "task_count", "regime_count", "embodiment_count", "expected_cells", "observed_endpoints",
    "verified_cells", "factorial_complete", "suite_attained", "suite_positive", "suite_negative",
    "representative", "axis_adequacy", "unbounded_environment", "robotics_competence", "future",
    "safety", "controller", "runtime", "hardware", "execution", "policy", "safety_authorized",
    "reserved0", "reserved1")


class Cert(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in CERT_U32]
    _fields_ += [(n, C.c_uint64) for n in
                 ("evidence", "audit_id", "provenance", "design_identity", "design_id",
                  "manifest_identity", "suite_id", "suite_cert_identity", "suite_summary_identity", "seal")]
    _fields_ += [("cells", Cell * MAX)]


SUMMARY_U32 = (
    "size", "abi", "status", "accepted", "complete", "abstained", "proposal", "reason",
    "task_count", "regime_count", "embodiment_count", "expected_cells", "observed_endpoints",
    "verified_cells", "factorial_complete", "suite_attained", "suite_positive", "suite_negative",
    "representative", "axis_adequacy", "unbounded_environment", "robotics_competence", "future", "execution")


class Summary(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in SUMMARY_U32]
    _fields_ += [(n, C.c_uint64) for n in ("audit_id", "design_id", "suite_id")]


def identity(lib, value):
    return lib.wm_certificate_content_id(C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def fourth_join(lib):
    plan = m500.m499.planning(lib)
    rep = m500.m499.replication(lib)
    call = m500.m499.invoke(lib, plan, rep, mutate=lambda q, p, pc, ps, r, rs: (
        setattr(q, "evidence", 50141), setattr(q, "join_id", 50142),
        setattr(q, "provenance", 50143), setattr(q, "seal", 50144)))
    assert call[0] == 0
    return call[1], call[2]


def suite(lib, joins, tuples):
    def mutate(q, manifest, bindings, certs, summaries):
        for endpoint, values in zip(manifest.endpoints, tuples):
            endpoint.task_id, endpoint.regime, endpoint.embodiment = values
        q.expected_manifest = identity(lib, manifest)
    call = m500.invoke(lib, joins, mutate=mutate)
    assert call[0] == 0
    return call[5], call[1], call[2]


def design(tasks=(100, 200), regimes=(300, 400), bodies=(500,)):
    value = Design(C.sizeof(Design), 165, 1, 1, 1, len(tasks), len(regimes), len(bodies), 0, 0, 0, 0,
                   50110, 50111, 50112, 50113)
    for array, items in ((value.task_ids, tasks), (value.regime_ids, regimes),
                         (value.embodiment_ids, bodies)):
        for index, item in enumerate(items):
            array[index] = item
    return value


def invoke(lib, upstream, d=None, capacity=16, mutate=None):
    manifest, suite_cert, suite_summary = [m500.clone(v) for v in upstream]
    d = Design.from_buffer_copy(bytes(d or design()))
    req = Req(C.sizeof(Req), 165, 1, 1, capacity, 0, 0, 0, 50101, 50102, 50103,
              identity(lib, d), identity(lib, manifest), identity(lib, suite_cert),
              identity(lib, suite_summary), C.pointer(d), C.pointer(manifest),
              C.pointer(suite_cert), C.pointer(suite_summary))
    out, summary = Cert(), Summary()
    C.memset(C.byref(out), 0xA5, C.sizeof(out)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(out), bytes(summary)
    if mutate:
        mutate(req, d, manifest, suite_cert, suite_summary)
    result = lib.wm_audit_presealed_factorial_benchmark_coverage(
        C.byref(req), C.byref(out), C.byref(summary))
    return result, out, summary, before, req, d, manifest, suite_cert, suite_summary


def rejected(call):
    return call[0] != 0 and bytes(call[1]) == call[3][0] and bytes(call[2]) == call[3][1]


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    for fn in ("wm_plan_exact_binomial_acceptance_boundaries", "wm_join_presealed_acceptance_boundary_attainment",
               "wm_audit_presealed_multi_endpoint_acceptance_suite", "wm_audit_presealed_factorial_benchmark_coverage"):
        getattr(lib, fn).restype = C.c_uint32
    first, second, negative = m500.join_fixtures(lib)
    fourth = fourth_join(lib)
    joins = (first, second, fourth, negative)
    canonical = ((100, 300, 500), (100, 400, 500), (200, 300, 500), (200, 400, 500))
    good_upstream = suite(lib, joins, canonical)
    good = invoke(lib, good_upstream)
    cert = good[1]
    complete = (good[0] == 0 and cert.complete and cert.factorial_complete and
                (cert.expected_cells, cert.observed_endpoints, cert.verified_cells) == (4, 4, 4) and
                [(cert.cells[i].task_index, cert.cells[i].regime_index, cert.cells[i].embodiment_index)
                 for i in range(4)] == [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0)] and
                [cert.cells[i].positive for i in range(4)] == [1, 1, 1, 0] and
                [cert.cells[i].negative for i in range(4)] == [0, 0, 0, 1] and
                cert.suite_negative and not cert.suite_attained)

    unavailable_upstream = suite(lib, (first, m500.unavailable_join(lib)),
                                 ((100, 200, 300), (101, 201, 301)))
    unavailable = invoke(lib, unavailable_upstream, design((100, 101), (200,), (300,)))
    capacity = invoke(lib, good_upstream, capacity=3)
    abstentions = (unavailable[0] == capacity[0] == 0 and unavailable[1].abstained and
                   capacity[1].abstained and [unavailable[1].reason, capacity[1].reason] == [1, 2])

    three = suite(lib, joins[:3], canonical[:3])
    duplicate = suite(lib, joins, (canonical[0], canonical[0], canonical[2], canonical[3]))
    outside = suite(lib, joins, (canonical[0], (100, 999, 500), canonical[2], canonical[3]))
    reordered = suite(lib, joins, (canonical[1], canonical[0], canonical[2], canonical[3]))
    bad = [
        invoke(lib, three), invoke(lib, duplicate), invoke(lib, outside), invoke(lib, reordered),
        invoke(lib, good_upstream, mutate=lambda q, d, m, c, s: setattr(d.task_ids, "__dummy", 0))
        if False else invoke(lib, good_upstream, mutate=lambda q, d, m, c, s: d.task_ids.__setitem__(0, 200)),
        invoke(lib, good_upstream, mutate=lambda q, d, m, c, s: d.task_ids.__setitem__(2, 999)),
        invoke(lib, good_upstream, mutate=lambda q, d, m, c, s: setattr(m.endpoints[0], "task_id", 999)),
        invoke(lib, good_upstream, mutate=lambda q, d, m, c, s: setattr(c, "suite_id", c.suite_id + 1)),
        invoke(lib, good_upstream, mutate=lambda q, d, m, c, s: setattr(q, "reserved0", 1)),
    ]
    refusal = all(rejected(x) for x in bad)
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before = bytes(shared)
    alias_code = lib.wm_audit_presealed_factorial_benchmark_coverage(
        C.byref(good[4]), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias = alias_code != 0 and bytes(shared) == before
    deterministic = bytes(cert) == bytes(invoke(lib, good_upstream)[1])
    authority = not any(getattr(cert, n) for n in
        ("representative", "axis_adequacy", "unbounded_environment", "robotics_competence", "future",
         "safety", "controller", "runtime", "hardware", "execution", "policy", "safety_authorized"))
    metadata = json.loads((R / "build-round501/worldmodel-action-filter-metadata.json").read_text())
    tests = subprocess.run(["ctest", "--test-dir", str(R / "build-round501"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    passed = tests.stdout.count("   Passed")
    gates = {
        "task_regime_embodiment_cartesian_product_covered_exactly_once": complete,
        "factorial_coverage_independent_of_mixed_endpoint_attainment": complete,
        "suite_unavailable_and_product_capacity_abstentions_distinct": abstentions,
        "missing_duplicate_outside_reordered_axis_edit_upstream_edit_reserved_and_alias_reject": refusal and alias,
        "byte_deterministic": deterministic,
        "representativeness_axis_adequacy_generalization_competence_future_safety_and_execution_denied": authority,
        "package_metadata_abi165": metadata.get("package_version") == "1.65.0" and
            metadata.get("presealed_factorial_benchmark_coverage_audit_abi_version") == 165,
        "native_suite_168_of_168": tests.returncode == 0 and passed == 168,
    }
    report = {"round": 501, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "factorial_shape": {"tasks": 2, "regimes": 2, "embodiments": 1, "cells": 4},
              "cell_results": [True, True, True, False],
              "abstention_diagnostics": [[unavailable[0], unavailable[1].reason], [capacity[0], capacity[1].reason]],
              "refusal_codes": [x[0] for x in bad] + [alias_code], "native_tests": f"{passed}/168",
              "claim_boundary": "exact coverage of one finite preregistered Cartesian product only; axis adequacy, representativeness, unbounded environments, general robotics competence, future performance, safety, and execution remain unproven",
              "execution_authorized": False, "project_complete": False}
    (R / "data/round-501-presealed-factorial-benchmark-coverage-audit.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
