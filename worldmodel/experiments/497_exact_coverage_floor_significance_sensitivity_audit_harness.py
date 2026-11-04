"""Focused ABI161 exact coverage-floor significance-sensitivity verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round497/Release/worldmodel_action_filter.dll"
LEVELS = 8
POINTS = 16


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m496 = load("r496_for_497", "496_exact_coverage_floor_inversion_harness.py")
Rep, RepSummary, Grid, Result = m496.Rep, m496.RepSummary, m496.Grid, m496.Result


class Level(C.Structure):
    _fields_ = [("num", C.c_uint64), ("den", C.c_uint64)]


class Family(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "role", "count",
                 "reserved0", "reserved1")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "family_id", "provenance", "seal")]
    _fields_ += [("levels", Level * LEVELS)]


class Row(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("index", "complete", "no_pass", "passing_count", "selected_index",
                 "every_point", "grid_monotone", "reserved0")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("delta_num", "delta_den", "selected_num", "selected_den")]
    _fields_ += [("results", Result * POINTS)]


class Req(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in
                ("size", "abi", "proposal", "revision", "stratum", "minimum_trials",
                 "direction", "equality", "limbs", "reserved0", "reserved1", "reserved2")]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "audit_id", "provenance", "expected_rep", "expected_grid",
                  "expected_family")]
    _fields_ += [("rep", C.POINTER(Rep)), ("summary", C.POINTER(RepSummary)),
                 ("grid", C.POINTER(Grid)), ("family", C.POINTER(Family))]


CERT_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "revision", "reason",
    "stratum", "level_count", "point_count", "evaluated_cells", "expected_cells", "exact",
    "every_cell", "within_rows", "across_deltas", "selected_monotone", "finite_curve",
    "primary_endpoint", "multiplicity", "continuous", "bernoulli", "independence", "iid",
    "representative", "future", "transport", "causal", "model_truth", "objective", "safety",
    "controller", "runtime", "hardware", "execution", "policy", "safety_authorized",
    "reserved0", "reserved1")


class Cert(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in CERT_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("evidence", "audit_id", "provenance", "rep_identity", "rep_id",
                  "grid_identity", "grid_id", "family_identity", "family_id", "seal")]
    _fields_ += [("rows", Row * LEVELS)]


SUMMARY_U32 = (
    "size", "abi", "status", "accepted", "complete", "abstained", "proposal", "reason",
    "stratum", "level_count", "point_count", "evaluated_cells", "expected_cells", "exact",
    "every_cell", "within_rows", "across_deltas", "selected_monotone", "finite_curve",
    "primary_endpoint", "multiplicity", "continuous", "execution")


class Summary(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in SUMMARY_U32]
    _fields_ += [(name, C.c_uint64) for name in
                 ("audit_id", "rep_id", "grid_id", "family_id")]


def clone(value):
    return type(value).from_buffer_copy(bytes(value))


def identity(lib, value):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def integer(big):
    return sum(int(big.limbs[index]) << (32 * index) for index in range(big.count))


def family(levels):
    value = Family(C.sizeof(Family), 161, 1, 1, 1, len(levels), 0, 0,
                   49710, 49711, 49712, 49713)
    for index, level in enumerate(levels):
        value.levels[index] = Level(*level)
    return value


def invoke(lib, replication, rep_summary,
           levels=((1, 32), (1, 2), (3, 4)),
           points=((1, 4), (1, 2), (3, 4)), minimum=1, limbs=0, mutate=None):
    rep, summary = clone(replication), clone(rep_summary)
    grid = m496.grid(points)
    delta_family = family(levels)
    request = Req(C.sizeof(Req), 161, 1, 1, 0, minimum, 1, 1, limbs, 0, 0, 0,
                  49701, 49702, 49703, identity(lib, rep), identity(lib, grid),
                  identity(lib, delta_family), C.pointer(rep), C.pointer(summary),
                  C.pointer(grid), C.pointer(delta_family))
    output, output_summary = Cert(), Summary()
    C.memset(C.byref(output), 0xA5, C.sizeof(output))
    C.memset(C.byref(output_summary), 0x5A, C.sizeof(output_summary))
    before = bytes(output), bytes(output_summary)
    if mutate:
        mutate(request, rep, summary, grid, delta_family)
    result = lib.wm_audit_exact_coverage_floor_significance_sensitivity(
        C.byref(request), C.byref(output), C.byref(output_summary))
    return result, output, output_summary, before, request, rep, summary, grid, delta_family


def rejected(call):
    return call[0] != 0 and bytes(call[1]) == call[3][0] and bytes(call[2]) == call[3][1]


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_audit_exact_coverage_floor_significance_sensitivity.restype = C.c_uint32
    replication, rep_summary = m496.seed(lib)
    good = invoke(lib, replication, rep_summary)
    certificate = good[1]
    decisions = [[row.results[p].passes for p in range(3)] for row in certificate.rows[:3]]
    selected = [None if row.no_pass else f"{row.selected_num}/{row.selected_den}"
                for row in certificate.rows[:3]]
    exact_tails = [[(integer(row.results[p].tail_num), integer(row.results[p].tail_den))
                    for p in range(3)] for row in certificate.rows[:3]]
    expected_tails = [[(13, 256), (5, 16), (189, 256)]] * 3
    exact = (good[0] == 0 and certificate.complete and certificate.finite_curve and
             certificate.evaluated_cells == certificate.expected_cells == 9 and
             decisions == [[0, 0, 0], [1, 1, 0], [1, 1, 1]] and
             selected == [None, "1/2", "3/4"] and exact_tails == expected_tails)

    unavailable = invoke(lib, replication, rep_summary, mutate=lambda q, r, s, g, f: (
        setattr(r, "status", 2), setattr(r, "audited", 0), setattr(r, "abstained", 1),
        setattr(r, "finite_audit", 0), setattr(r, "reason", 1), setattr(s, "status", 2),
        setattr(s, "audited", 0), setattr(s, "abstained", 1), setattr(s, "finite_audit", 0),
        setattr(s, "reason", 1), setattr(q, "expected_rep", identity(lib, r))))
    insufficient = invoke(lib, replication, rep_summary, minimum=5)
    universal = invoke(lib, replication, rep_summary, levels=((1, 32),))
    capacity = invoke(lib, replication, rep_summary, levels=((1, 2),),
                      points=((2147483647, 4294967295),), limbs=1)
    abstentions = [unavailable, insufficient, universal, capacity]
    abstention_gate = (all(call[0] == 0 and call[1].abstained for call in abstentions) and
                       [call[1].reason for call in abstentions] == [1, 2, 3, 4])

    bad = [
        invoke(lib, replication, rep_summary, levels=((1, 2), (1, 2))),
        invoke(lib, replication, rep_summary, levels=((1, 2), (1, 4))),
        invoke(lib, replication, rep_summary,
               mutate=lambda q, r, s, g, f: setattr(f, "role", 0)),
        invoke(lib, replication, rep_summary,
               mutate=lambda q, r, s, g, f: setattr(q, "expected_family", q.expected_family + 1)),
        invoke(lib, replication, rep_summary,
               mutate=lambda q, r, s, g, f: setattr(q, "reserved0", 1)),
        invoke(lib, replication, rep_summary,
               mutate=lambda q, r, s, g, f: setattr(s, "contribution_count", 99)),
        invoke(lib, replication, rep_summary,
               mutate=lambda q, r, s, g, f: setattr(q, "direction", 2)),
    ]
    refusal = all(rejected(call) for call in bad)
    request = good[4]
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before = bytes(shared)
    alias_result = lib.wm_audit_exact_coverage_floor_significance_sensitivity(
        C.byref(request), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias = alias_result == 7 and bytes(shared) == before
    deterministic = bytes(certificate) == bytes(invoke(lib, replication, rep_summary)[1])
    authority = not any(getattr(certificate, name) for name in
                        ("primary_endpoint", "multiplicity", "continuous", "bernoulli",
                         "independence", "iid", "representative", "future", "transport",
                         "causal", "model_truth", "objective", "safety", "controller",
                         "runtime", "hardware", "execution", "policy", "safety_authorized"))
    metadata = json.loads((R / "build-round497/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round497"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    passed = suite.stdout.count("   Passed")
    gates = {
        "replication_grid_family_roles_and_seals_content_bound": bool(
            certificate.rep_identity and certificate.grid_identity and
            certificate.family_identity and certificate.seal),
        "complete_exact_matrix_and_expected_monotone_curve": exact,
        "four_distinct_accepted_abstentions": abstention_gate,
        "duplicate_order_role_identity_reserved_summary_direction_and_alias_reject": refusal and alias,
        "byte_deterministic": deterministic,
        "endpoint_multiplicity_sampling_future_transport_causality_safety_authority_denied": authority,
        "package_metadata_abi161": metadata.get("package_version") == "1.61.0" and
            metadata.get("exact_coverage_floor_significance_sensitivity_abi_version") == 161,
        "native_suite_164_of_164": suite.returncode == 0 and passed == 164,
    }
    report = {
        "round": 497,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "delta_family": ["1/32", "1/2", "3/4"],
        "grid": ["1/4", "1/2", "3/4"],
        "exact_tail_matrix": [["13/256", "5/16", "189/256"]] * 3,
        "decision_matrix": [[bool(value) for value in row] for row in decisions],
        "selected_floors": selected,
        "abstention_diagnostics": [[call[0], call[1].reason] for call in abstentions],
        "refusal_codes": [call[0] for call in bad] + [alias_result],
        "native_tests": f"{passed}/164",
        "claim_boundary": "sealed finite sensitivity curve only; endpoint choice, multiplicity control, sampling assumptions, continuous optimality, future coverage, transport, causality, safety, and execution remain unproven and unauthorized",
        "execution_authorized": False,
        "project_complete": False,
    }
    (R / "data/round-497-exact-coverage-floor-significance-sensitivity.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
