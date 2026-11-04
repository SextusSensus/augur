"""Focused ABI166 disjoint held-out generalization-challenge verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round502/Release/worldmodel_action_filter.dll"
MAX = 16


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


m501 = load("r501_for_502", "501_presealed_factorial_benchmark_coverage_audit_harness.py")
m500 = m501.m500


class Endpoint(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ("index", "novelty", "reserved0", "reserved1")]
    _fields_ += [(n, C.c_uint64) for n in
                 ("endpoint_id", "task_id", "regime_id", "embodiment_id", "expected_cert", "expected_summary")]


class Manifest(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in
                ("size", "abi", "proposal", "revision", "role", "count", "reserved0", "reserved1")]
    _fields_ += [(n, C.c_uint64) for n in ("evidence", "challenge_id", "provenance", "seal")]
    _fields_ += [("endpoints", Endpoint * MAX)]


class Req(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in
                ("size", "abi", "proposal", "revision", "capacity", "reserved0", "reserved1", "reserved2")]
    _fields_ += [(n, C.c_uint64) for n in
                 ("evidence", "audit_id", "provenance", "expected_design", "expected_coverage_cert",
                  "expected_coverage_summary", "expected_manifest", "expected_suite_manifest",
                  "expected_suite_cert", "expected_suite_summary")]
    _fields_ += [("design", C.POINTER(m501.Design)), ("coverage_cert", C.POINTER(m501.Cert)),
                 ("coverage_summary", C.POINTER(m501.Summary)), ("manifest", C.POINTER(Manifest)),
                 ("suite_manifest", C.POINTER(m500.Manifest)), ("suite_cert", C.POINTER(m500.Cert)),
                 ("suite_summary", C.POINTER(m500.Summary))]


class Result(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ("index", "novelty", "positive", "negative")]
    _fields_ += [(n, C.c_uint64) for n in ("endpoint_id", "task_id", "regime_id", "embodiment_id")]


CERT_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "revision", "reason", "count",
    "evaluated", "positive_count", "negative_count", "failure_count", "disjoint", "novelty_exact",
    "attained", "valid_positive", "valid_negative", "distribution_generalization", "representative",
    "environmental_sufficiency", "robotics_competence", "safety", "controller", "runtime", "hardware",
    "execution", "policy", "safety_authorized", "reserved0", "reserved1")


class Cert(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in CERT_U32]
    _fields_ += [(n, C.c_uint64) for n in
                 ("evidence", "audit_id", "provenance", "design_identity", "design_id", "coverage_identity",
                  "manifest_identity", "challenge_id", "suite_manifest_identity", "suite_cert_identity",
                  "suite_summary_identity", "seal")]
    _fields_ += [("failure_indices", C.c_uint32 * MAX), ("results", Result * MAX)]


SUMMARY_U32 = (
    "size", "abi", "status", "accepted", "complete", "abstained", "proposal", "reason", "count",
    "evaluated", "positive_count", "negative_count", "failure_count", "disjoint", "novelty_exact",
    "attained", "valid_positive", "valid_negative", "distribution_generalization", "representative",
    "environmental_sufficiency", "robotics_competence", "safety", "execution")


class Summary(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in SUMMARY_U32]
    _fields_ += [(n, C.c_uint64) for n in ("audit_id", "design_id", "challenge_id")]


def identity(lib, value):
    return lib.wm_certificate_content_id(C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def challenge_suite(lib, joins, tuples):
    def mutate(q, manifest, bindings, certs, summaries):
        for i, (endpoint, values) in enumerate(zip(manifest.endpoints, tuples)):
            endpoint.endpoint_id = 110 + 10 * i
            endpoint.task_id, endpoint.regime, endpoint.embodiment = values
        q.expected_manifest = identity(lib, manifest)
    call = m500.invoke(lib, joins, mutate=mutate)
    assert call[0] == 0
    return call[5], call[1], call[2]


def fixtures(lib):
    first, second, negative = m500.join_fixtures(lib)
    fourth = m501.fourth_join(lib)
    train_tuples = ((100, 300, 500), (100, 400, 500), (200, 300, 500), (200, 400, 500))
    coverage = m501.invoke(lib, m501.suite(lib, (first, second, fourth, negative), train_tuples))
    assert coverage[0] == 0 and coverage[1].factorial_complete
    challenge_tuples = ((900, 300, 500), (100, 900, 500), (100, 300, 900), (901, 901, 901))
    held_out_suite = challenge_suite(lib, (first, second, fourth, negative), challenge_tuples)
    return (coverage[5], coverage[1], coverage[2]), held_out_suite, challenge_tuples


def invoke(lib, coverage, suite, tuples, masks=(1, 2, 4, 7), capacity=16, mutate=None):
    design, coverage_cert, coverage_summary = [type(v).from_buffer_copy(bytes(v)) for v in coverage]
    suite_manifest, suite_cert, suite_summary = [type(v).from_buffer_copy(bytes(v)) for v in suite]
    manifest = Manifest(C.sizeof(Manifest), 166, 1, 1, 1, len(tuples), 0, 0, 50210, 50211, 50212, 50213)
    for i, (values, mask) in enumerate(zip(tuples, masks)):
        source = suite_manifest.endpoints[i]
        manifest.endpoints[i] = Endpoint(i, mask, 0, 0, source.endpoint_id, *values,
                                         source.expected_cert, source.expected_summary)
    req = Req(C.sizeof(Req), 166, 1, 1, capacity, 0, 0, 0, 50201, 50202, 50203,
              identity(lib, design), identity(lib, coverage_cert), identity(lib, coverage_summary),
              identity(lib, manifest), identity(lib, suite_manifest), identity(lib, suite_cert),
              identity(lib, suite_summary), C.pointer(design), C.pointer(coverage_cert),
              C.pointer(coverage_summary), C.pointer(manifest), C.pointer(suite_manifest),
              C.pointer(suite_cert), C.pointer(suite_summary))
    out, summary = Cert(), Summary()
    C.memset(C.byref(out), 0xA5, C.sizeof(out)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(out), bytes(summary)
    if mutate: mutate(req, design, coverage_cert, coverage_summary, manifest, suite_manifest, suite_cert, suite_summary)
    code = lib.wm_audit_presealed_out_of_design_generalization_challenge(C.byref(req), C.byref(out), C.byref(summary))
    return code, out, summary, before, req, design, coverage_cert, coverage_summary, manifest, suite_manifest, suite_cert, suite_summary


def rejected(call):
    return call[0] != 0 and bytes(call[1]) == call[3][0] and bytes(call[2]) == call[3][1]


def main():
    lib = C.CDLL(str(DLL)); lib.wm_certificate_content_id.restype = C.c_uint64
    for fn in ("wm_plan_exact_binomial_acceptance_boundaries", "wm_join_presealed_acceptance_boundary_attainment",
               "wm_audit_presealed_multi_endpoint_acceptance_suite", "wm_audit_presealed_factorial_benchmark_coverage",
               "wm_audit_presealed_out_of_design_generalization_challenge"):
        getattr(lib, fn).restype = C.c_uint32
    coverage, suite, tuples = fixtures(lib)
    good = invoke(lib, coverage, suite, tuples); c = good[1]
    complete = bool(good[0] == 0 and c.complete and c.disjoint and c.novelty_exact and
                [c.results[i].novelty for i in range(4)] == [1, 2, 4, 7] and
                [c.results[i].positive for i in range(4)] == [1, 1, 1, 0] and
                [c.results[i].negative for i in range(4)] == [0, 0, 0, 1] and
                (c.positive_count, c.negative_count, c.failure_count) == (3, 1, 1) and
                c.failure_indices[0] == 3 and not c.attained and c.valid_negative)

    first, _second, _negative = m500.join_fixtures(lib)
    unavailable_suite = challenge_suite(lib, (first, m500.unavailable_join(lib)),
                                        ((900, 300, 500), (100, 900, 500)))
    unavailable = invoke(lib, coverage, unavailable_suite, ((900, 300, 500), (100, 900, 500)), (1, 2))
    capacity = invoke(lib, coverage, suite, tuples, capacity=3)
    abstain = (unavailable[0] == capacity[0] == 0 and unavailable[1].abstained and capacity[1].abstained and
               [unavailable[1].reason, capacity[1].reason] == [1, 2])

    bad = [
        invoke(lib, coverage, suite, tuples, masks=(1, 1, 4, 7)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(m.endpoints[0], "task_id", 100)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(m.endpoints[1], "task_id", 900)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(m.endpoints[0], "endpoint_id", c.cells[0].endpoint_id)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(m, "count", 3)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(m.endpoints[4], "endpoint_id", 999)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(sm.endpoints[0], "task_id", 999)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(c, "audit_id", c.audit_id + 1)),
        invoke(lib, coverage, suite, tuples, mutate=lambda q,d,c,cs,m,sm,sc,ss: setattr(q, "reserved0", 1)),
    ]
    refusal = all(rejected(x) for x in bad)
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary))); before = bytes(shared)
    alias_code = lib.wm_audit_presealed_out_of_design_generalization_challenge(
        C.byref(good[4]), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias = alias_code != 0 and bytes(shared) == before
    deterministic = bytes(c) == bytes(invoke(lib, coverage, suite, tuples)[1])
    authority = not any(getattr(c, n) for n in
        ("distribution_generalization", "representative", "environmental_sufficiency", "robotics_competence",
         "safety", "controller", "runtime", "hardware", "execution", "policy", "safety_authorized"))
    metadata = json.loads((R / "build-round502/worldmodel-action-filter-metadata.json").read_text())
    tests = subprocess.run(["ctest", "--test-dir", str(R / "build-round502"), "-C", "Release", "--output-on-failure"],
                           capture_output=True, text=True)
    passed = tests.stdout.count("   Passed")
    gates = {
        "novel_task_regime_embodiment_and_composed_masks_exact": complete,
        "held_out_set_disjoint_and_mixed_results_preserved": complete,
        "suite_unavailable_and_capacity_abstentions_distinct": abstain,
        "false_novelty_leakage_duplicate_reuse_omission_hidden_edit_reserved_and_alias_reject": refusal and alias,
        "byte_deterministic": deterministic,
        "distribution_generalization_representativeness_sufficiency_competence_safety_and_execution_denied": authority,
        "package_metadata_abi166": metadata.get("package_version") == "1.66.0" and
            metadata.get("presealed_out_of_design_generalization_challenge_abi_version") == 166,
        "native_suite_169_of_169": tests.returncode == 0 and passed == 169,
    }
    report = {"round": 502, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "challenge_novelty_masks": [1, 2, 4, 7], "challenge_results": [True, True, True, False],
              "failure_indices": [3], "abstention_diagnostics": [[unavailable[0], unavailable[1].reason],
              [capacity[0], capacity[1].reason]], "refusal_codes": [x[0] for x in bad] + [alias_code],
              "native_tests": f"{passed}/169",
              "claim_boundary": "finite predeclared disjoint challenges only; distribution-wide generalization, representative environments, general robotics competence, safety, and execution remain unproven",
              "execution_authorized": False, "project_complete": False}
    (R / "data/round-502-presealed-out-of-design-generalization-challenge.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2)); return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
