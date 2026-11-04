"""Focused logical ABI102 unique robust proposal receipt verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round438/Release/worldmodel_action_filter.dll"

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

f = load("r437_for_438", "437_robust_finite_frontier_harness.py")
Frontier = f.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in ("size", "abi", "proposal", "revision")]
    _fields_ += [(z, C.c_uint64) for z in ("evidence", "proposal_id", "provenance", "frontier_identity")]
    _fields_ += [("frontier", C.POINTER(Frontier))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "proposed", "abstained", "revision",
                 "frontier_status", "candidate_count", "admissible_count", "frontier_count",
                 "quantity", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "proposal_id", "provenance", "frontier_id", "frontier_identity",
                  "frontier_provenance", "objective", "constraints", "embodiment", "space",
                  "clock", "alpha_num", "alpha_den", "candidate", "context_identity")]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "proposed", "abstained", "proposal",
                 "runtime", "hardware", "execution", "selection", "ranking", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in ("proposal_id", "frontier_id", "candidate")]

def identity(lib, value): return f.p.identity(lib, value)

def call(lib, frontier, expected=None):
    expected = identity(lib, frontier) if expected is None else expected
    req = Req(C.sizeof(Req), 102, 1, 1, 43801, 43802, 43803, expected, C.pointer(frontier))
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_issue_unique_robust_proposal(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(x): return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]
def clone(x): return type(x).from_buffer_copy(bytes(x))

def main():
    lib = C.CDLL(str(DLL)); lib.wm_issue_unique_robust_proposal.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = f.p.r435.parents(lib)
    base_call = f.p.r435.call(lib, expectation, chance, cvar, tree); assert base_call[0] == 0
    base = base_call[1]
    make = lambda serial, expected, risk, possible=0: f.p.candidate(base, serial, expected, risk, possible)
    best = make(1, (.10, .20), (.20, .30), 4)
    worse = make(2, (.50, .60), (.70, .80), 6)
    crossed = make(3, (.50, .60), (.10, .15), 5)
    inadmissible = make(4, (.01, .02), (.02, .03), 12)
    inadmissible2 = make(5, (.70, .80), (.80, .90), 11)

    unique_frontier = f.invoke(lib, [worse, best])[1]
    multiple_frontier = f.invoke(lib, [best, crossed])[1]
    empty_frontier = f.invoke(lib, [inadmissible, inadmissible2])[1]
    unique = call(lib, unique_frontier)
    unique_ok = (unique[0] == 0 and unique[1].status == 1 and unique[1].proposed == 1 and
                 unique[1].abstained == 0 and unique[1].candidate == best.candidate and
                 unique[1].context_identity == identity(lib, best) and
                 unique[1].frontier_identity == identity(lib, unique_frontier))
    multiple, empty = call(lib, multiple_frontier), call(lib, empty_frontier)
    abstention_ok = all(x[0] == 0 and x[1].status == 2 and x[1].abstained == 1 and
                        not x[1].proposed and not x[1].candidate and not x[1].context_identity
                        for x in (multiple, empty))
    deterministic = bytes(unique[1]) == bytes(call(lib, unique_frontier)[1])

    bad = [call(lib, unique_frontier, identity(lib, unique_frontier) + 1)]
    for field, value in (("accepted", 0), ("valid", 0), ("count", 0),
                         ("frontier_count", 2), ("admissible_count", 0),
                         ("objective", 0), ("common_den", 0)):
        x = clone(unique_frontier); setattr(x, field, value); bad.append(call(lib, x))
    unordered = clone(unique_frontier)
    unordered.candidate_ids[0], unordered.candidate_ids[1] = unordered.candidate_ids[1], unordered.candidate_ids[0]
    bad.append(call(lib, unordered))
    hidden = clone(unique_frontier); hidden.candidate_ids[hidden.count] = 99; bad.append(call(lib, hidden))
    asymmetric = clone(unique_frontier); asymmetric.relation[1] = 3; bad.append(call(lib, asymmetric))
    witness = clone(unique_frontier); witness.witness_ids[1] = 999; bad.append(call(lib, witness))
    invalid_identity = clone(unique_frontier); invalid_identity.context_identities[0] = 0; bad.append(call(lib, invalid_identity))
    refusal_codes = [x[0] for x in bad]
    refusal_ok = all(rejected(x) for x in bad)

    req = Req(C.sizeof(Req), 102, 1, 1, 43801, 43802, 43803,
              identity(lib, unique_frontier), C.pointer(unique_frontier))
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before_alias = bytes(shared)
    alias_rc = lib.wm_issue_unique_robust_proposal(C.byref(req), C.cast(shared, C.POINTER(Cert)),
                                                   C.cast(shared, C.POINTER(Summary)))
    alias_ok = alias_rc == 7 and bytes(shared) == before_alias
    authority = not any((unique[2].runtime, unique[2].hardware, unique[2].execution,
                         unique[2].selection, unique[2].ranking, unique[2].policy, unique[2].safety))
    no_float_surface = all(t is not C.c_double and t is not C.c_float for _, t in Frontier._fields_)
    metadata = json.loads((R / "build-round438/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round438"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "unique_frontier_preserves_candidate_context_and_full_frontier_identity": unique_ok,
        "empty_and_nonunique_frontiers_abstain_without_tiebreak": abstention_ok,
        "deterministic_content_bound_receipt": deterministic,
        "stale_malformed_noncanonical_hidden_tail_and_alias_reject_atomically": refusal_ok and alias_ok,
        "nonfinite_values_unrepresentable_in_integer_only_abi101_surface": no_float_surface,
        "selection_ranking_policy_runtime_hardware_safety_execution_denied": authority,
        "package_metadata_abi102": metadata.get("package_version") == "1.2.0" and metadata.get("unique_robust_proposal_abi_version") == 102,
        "native_suite_105_of_105": suite.returncode == 0 and count == 105,
    }
    report = {"round": 438, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "refusal_codes": refusal_codes, "alias_code": alias_rc,
              "unique_candidate_is_execution_permission": False, "native_tests": f"{count}/105",
              "execution_authorized": False, "project_complete": False}
    (R / "data/round-438-unique-robust-proposal.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
