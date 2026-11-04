"""Focused ABI164 required multi-endpoint acceptance-suite verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round500/Release/worldmodel_action_filter.dll"
MAX_ENDPOINTS = 16


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m499 = load("r499_for_500", "499_presealed_acceptance_boundary_attainment_join_harness.py")
JoinCert, JoinSummary = m499.Cert, m499.Summary


class Endpoint(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in ("index", "role", "reserved0", "reserved1")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("endpoint_id", "task_id", "regime", "embodiment", "expected_cert",
                  "expected_summary")]


class Manifest(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "role", "count", "reserved0", "reserved1")]
    _fields_ += [(name, C.c_uint64) for name in ("evidence", "suite_id", "provenance", "seal")]
    _fields_ += [("endpoints", Endpoint * MAX_ENDPOINTS)]


class Binding(C.Structure):
    _fields_ = [("certificate", C.POINTER(JoinCert)), ("summary", C.POINTER(JoinSummary))]


class Req(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "binding_count", "capacity",
                 "reserved0", "reserved1")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "audit_id", "provenance", "expected_manifest")]
    _fields_ += [("manifest", C.POINTER(Manifest)), ("bindings", C.POINTER(Binding))]


class Result(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("index", "role", "positive", "negative")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("endpoint_id", "task_id", "regime", "embodiment", "cert_identity",
                  "summary_identity", "join_id")]


CERT_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "revision", "reason",
    "endpoint_count", "evaluated_count", "positive_count", "negative_count", "failure_count",
    "every_present", "canonical_order", "suite_attained", "valid_positive", "valid_negative",
    "multiplicity", "representative", "robotics_competence", "training_success", "future",
    "transport", "causal", "safety", "controller", "runtime", "hardware", "execution", "policy",
    "safety_authorized", "reserved0", "reserved1")


class Cert(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in CERT_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "audit_id", "provenance", "manifest_identity", "suite_id", "seal")]
    _fields_ += [("failure_indices", C.c_uint32 * MAX_ENDPOINTS),
                 ("results", Result * MAX_ENDPOINTS)]


SUMMARY_U32 = (
    "size", "abi", "status", "accepted", "complete", "abstained", "proposal", "reason",
    "endpoint_count", "evaluated_count", "positive_count", "negative_count", "failure_count",
    "every_present", "canonical_order", "suite_attained", "valid_positive", "valid_negative",
    "multiplicity", "representative", "robotics_competence", "training_success", "future",
    "execution")


class Summary(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in SUMMARY_U32]
    _fields_ += [(name, C.c_uint64) for name in ("audit_id", "suite_id", "manifest_identity")]


def clone(value):
    return type(value).from_buffer_copy(bytes(value))


def identity(lib, value):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def join_fixtures(lib):
    plan = m499.planning(lib)
    positive_rep = m499.replication(lib)
    negative_rep = m499.replication(lib, negative=True)
    first = m499.invoke(lib, plan, positive_rep)
    second = m499.invoke(
        lib, plan, positive_rep,
        mutate=lambda q, p, pc, ps, r, rs: (
            setattr(q, "evidence", 50021), setattr(q, "join_id", 50022),
            setattr(q, "provenance", 50023), setattr(q, "seal", 50024)))
    negative = m499.invoke(
        lib, plan, negative_rep,
        mutate=lambda q, p, pc, ps, r, rs: (
            setattr(q, "evidence", 50031), setattr(q, "join_id", 50032),
            setattr(q, "provenance", 50033), setattr(q, "seal", 50034)))
    assert first[0] == second[0] == negative[0] == 0
    return (first[1], first[2]), (second[1], second[2]), (negative[1], negative[2])


def unavailable_join(lib):
    plan = m499.planning(lib)
    rep, summary = m499.replication(lib)
    rep, summary = clone(rep), clone(summary)
    rep.status, rep.audited, rep.abstained, rep.reason, rep.finite_audit = 2, 0, 1, 1, 0
    summary.status, summary.audited, summary.abstained, summary.reason, summary.finite_audit = 2, 0, 1, 1, 0
    call = m499.invoke(lib, plan, (rep, summary))
    assert call[0] == 0 and call[1].abstained
    return call[1], call[2]


def invoke(lib, joins, capacity=16, mutate=None):
    certificates = [clone(pair[0]) for pair in joins]
    summaries = [clone(pair[1]) for pair in joins]
    manifest = Manifest(C.sizeof(Manifest), 164, 1, 1, 1, len(joins), 0, 0,
                        50010, 50011, 50012, 50013)
    bindings = (Binding * len(joins))()
    for index in range(len(joins)):
        manifest.endpoints[index] = Endpoint(
            index, 1, 0, 0, 10 * (index + 1), 100 + index, 200 + index, 300 + index,
            identity(lib, certificates[index]), identity(lib, summaries[index]))
        bindings[index] = Binding(C.pointer(certificates[index]), C.pointer(summaries[index]))
    request = Req(C.sizeof(Req), 164, 1, 1, len(joins), capacity, 0, 0,
                  50001, 50002, 50003, identity(lib, manifest), C.pointer(manifest), bindings)
    output, output_summary = Cert(), Summary()
    C.memset(C.byref(output), 0xA5, C.sizeof(output))
    C.memset(C.byref(output_summary), 0x5A, C.sizeof(output_summary))
    before = bytes(output), bytes(output_summary)
    if mutate:
        mutate(request, manifest, bindings, certificates, summaries)
    result = lib.wm_audit_presealed_multi_endpoint_acceptance_suite(
        C.byref(request), C.byref(output), C.byref(output_summary))
    return result, output, output_summary, before, request, manifest, bindings, certificates, summaries


def rejected(call):
    return call[0] != 0 and bytes(call[1]) == call[3][0] and bytes(call[2]) == call[3][1]


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_plan_exact_binomial_acceptance_boundaries.restype = C.c_uint32
    lib.wm_join_presealed_acceptance_boundary_attainment.restype = C.c_uint32
    lib.wm_audit_presealed_multi_endpoint_acceptance_suite.restype = C.c_uint32
    first, second, negative = join_fixtures(lib)
    all_positive = invoke(lib, (first, second))
    mixed = invoke(lib, (first, negative))
    p, n = all_positive[1], mixed[1]
    positive_gate = (all_positive[0] == 0 and p.complete and p.suite_attained and p.valid_positive and
                     not p.valid_negative and p.positive_count == 2 and p.failure_count == 0 and
                     [p.results[i].positive for i in range(2)] == [1, 1])
    mixed_gate = (mixed[0] == 0 and n.complete and not n.suite_attained and n.valid_negative and
                  not n.valid_positive and (n.positive_count, n.negative_count, n.failure_count) == (1, 1, 1) and
                  n.failure_indices[0] == 1 and
                  [n.results[i].positive for i in range(2)] == [1, 0] and
                  [n.results[i].negative for i in range(2)] == [0, 1])

    upstream_abstention = invoke(lib, (first, unavailable_join(lib)))
    capacity_abstention = invoke(lib, (first, second), capacity=1)
    abstention_gate = (upstream_abstention[0] == capacity_abstention[0] == 0 and
                       upstream_abstention[1].abstained and capacity_abstention[1].abstained and
                       [upstream_abstention[1].reason, capacity_abstention[1].reason] == [1, 2])

    bad = [
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: (
            setattr(b[0], "certificate", C.pointer(c[1])), setattr(b[0], "summary", C.pointer(s[1])),
            setattr(b[1], "certificate", C.pointer(c[0])), setattr(b[1], "summary", C.pointer(s[0])))),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(q, "binding_count", 1)),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(m.endpoints[1], "endpoint_id", 10)),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(m.endpoints[1], "role", 0)),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(
            m.endpoints[1], "expected_cert", m.endpoints[0].expected_cert)),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(
            b[1], "certificate", C.pointer(c[0]))),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(c[1], "join_id", c[1].join_id + 1)),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(q, "reserved0", 1)),
        invoke(lib, (first, second), mutate=lambda q, m, b, c, s: setattr(m.endpoints[2], "endpoint_id", 99)),
    ]
    refusal = all(rejected(call) for call in bad)
    request = all_positive[4]
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before = bytes(shared)
    alias_result = lib.wm_audit_presealed_multi_endpoint_acceptance_suite(
        C.byref(request), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias = alias_result == 7 and bytes(shared) == before
    deterministic = bytes(p) == bytes(invoke(lib, (first, second))[1])
    authority = not any(getattr(p, name) for name in
        ("multiplicity", "representative", "robotics_competence", "training_success", "future",
         "transport", "causal", "safety", "controller", "runtime", "hardware", "execution",
         "policy", "safety_authorized"))
    metadata = json.loads((R / "build-round500/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round500"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    passed = suite.stdout.count("   Passed")
    gates = {
        "manifest_endpoint_task_regime_embodiment_and_upstream_identities_bound": bool(
            p.manifest_identity and p.suite_id and p.seal and all(p.results[i].cert_identity for i in range(2))),
        "all_positive_required_suite_attained": positive_gate,
        "mixed_suite_complete_negative_and_failure_index_preserved": mixed_gate,
        "upstream_unavailable_and_certificate_capacity_abstentions_distinct": abstention_gate,
        "permutation_omission_duplicate_role_replacement_edit_reserved_hidden_and_alias_reject": refusal and alias,
        "byte_deterministic": deterministic,
        "multiplicity_representativeness_competence_training_future_transport_causality_safety_authority_denied": authority,
        "package_metadata_abi164": metadata.get("package_version") == "1.64.0" and
            metadata.get("presealed_multi_endpoint_acceptance_suite_audit_abi_version") == 164,
        "native_suite_167_of_167": suite.returncode == 0 and passed == 167,
    }
    report = {
        "round": 500,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "endpoint_ids": [10, 20],
        "all_positive_fixture": {"results": [True, True], "suite_attained": True},
        "mixed_fixture": {"results": [True, False], "suite_attained": False,
                          "valid_negative_suite": True, "failure_indices": [1]},
        "abstention_diagnostics": [[upstream_abstention[0], upstream_abstention[1].reason],
                                    [capacity_abstention[0], capacity_abstention[1].reason]],
        "refusal_codes": [call[0] for call in bad] + [alias_result],
        "native_tests": f"{passed}/167",
        "claim_boundary": "conjunction of the finite required endpoints in one sealed suite only; multiplicity control, benchmark representativeness, general robotics competence, training success, future performance, transport, causality, safety, and execution remain unproven and unauthorized",
        "execution_authorized": False,
        "project_complete": False,
    }
    (R / "data/round-500-presealed-multi-endpoint-acceptance-suite-audit.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
