"""Focused logical ABI109 verified clock-lineage join verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round445/Release/worldmodel_action_filter.dll"

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

p = load("r444_for_445", "444_robust_temporal_slew_envelope_harness.py")
Slew = p.Cert
Revalidation = p.p.p.p.r.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal", "revision", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "join_id", "provenance", "slew_identity",
                  "revalidation_identity", "declared_sample_time")]
    _fields_ += [("slew", C.POINTER(Slew)), ("revalidation", C.POINTER(Revalidation))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "verified", "abstained", "revision",
                 "slew_feasible", "live_revalidated", "candidate_match", "context_match",
                 "embodiment_match", "space_match", "live_state_match", "clock_match",
                 "sample_time_match", "reserved")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "join_id", "provenance", "slew_identity", "slew_id",
                  "revalidation_identity", "revalidation_id", "candidate", "context_identity",
                  "embodiment", "space", "live_state", "verified_clock", "verified_sample_time")]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "verified", "abstained", "proposal",
                 "limiter", "controller", "runtime", "hardware", "execution", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("join_id", "candidate", "live_state", "verified_clock")]

def identity(lib, x): return p.identity(lib, x)
def clone(x): return type(x).from_buffer_copy(bytes(x))

def call(lib, slew, live, expected_slew=None, expected_live=None, sample_time=None, mutate=None):
    expected_slew = identity(lib, slew) if expected_slew is None else expected_slew
    expected_live = identity(lib, live) if expected_live is None else expected_live
    sample_time = live.sample_time if sample_time is None else sample_time
    q = Req(C.sizeof(Req), 109, 1, 1, 0, 0, 44501, 44502, 44503,
            expected_slew, expected_live, sample_time, C.pointer(slew), C.pointer(live))
    if mutate: mutate(q)
    out, summary = Cert(), Summary()
    C.memset(C.byref(out), 0xA5, C.sizeof(out)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(out), bytes(summary)
    rc = lib.wm_join_verified_clock_lineage(C.byref(q), C.byref(out), C.byref(summary))
    return rc, out, summary, before

def rejected(x):
    return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]

def chain(lib, stale=False):
    expectation, chance, cvar, tree, keep = p.p.p.p.r.f.p.f.p.r435.parents(lib)
    base = p.p.p.p.r.f.p.f.p.r435.call(lib, expectation, chance, cvar, tree)[1]
    best = p.p.p.p.r.f.p.f.p.candidate(base, 1, (.1, .2), (.2, .3), 4)
    worse = p.p.p.p.r.f.p.f.p.candidate(base, 2, (.5, .6), (.7, .8), 6)
    frontier = p.p.p.p.r.f.p.f.invoke(lib, [best, worse])[1]
    proposal = p.p.p.p.r.f.p.call(lib, frontier)[1]
    fresh = p.p.p.p.r.f.call(lib, proposal, (100, 111 if stale else 110, 10))[1]
    live = p.p.p.p.r.call(lib, fresh)[1]
    action = (p.p.p.p.call(lib, live, 0, candidate=0)[1] if stale else
              p.p.p.p.call(lib, live, 1, [1, 2], [.1, -.2], [-1., -1.], [1., 1.],
                            candidate=live.candidate)[1])
    mapping = p.p.p.call(lib, action, list(action.axes[:action.count]), [1] * action.count,
                         candidate=action.candidate, target_embodiment=live.embodiment,
                         target_space=live.space)[1]
    calibration = p.p.call(lib, mapping, candidate=mapping.candidate)[1]
    return live, calibration

def main():
    lib = C.CDLL(str(DLL)); lib.wm_join_verified_clock_lineage.restype = C.c_uint32
    live, calibration = chain(lib)
    values = list(calibration.values[:calibration.count])
    feasible_slew = p.call(lib, calibration, values, [0.] * calibration.count,
                           clocks=(live.clock, live.clock))[1]
    good = call(lib, feasible_slew, live)
    predicates = ("candidate_match", "context_match", "embodiment_match", "space_match",
                  "live_state_match", "clock_match", "sample_time_match")
    verified_ok = (good[0] == 0 and good[1].verified and not good[1].abstained and
                   good[1].candidate == live.candidate and
                   all(getattr(good[1], field) == 1 for field in predicates) and
                   good[1].slew_identity == identity(lib, feasible_slew) and
                   good[1].revalidation_identity == identity(lib, live))

    infeasible_slew = p.call(lib, calibration, [0.] * calibration.count,
                             [abs(v) * .5 for v in values], clocks=(live.clock, live.clock))[1]
    infeasible = call(lib, infeasible_slew, live)
    live_stale, calibration_stale = chain(lib, stale=True)
    stale_slew = p.call(lib, calibration_stale, candidate=0,
                        clocks=(live_stale.clock, live_stale.clock))[1]
    upstream = call(lib, stale_slew, live_stale)
    abstention_ok = all(x[0] == 0 and x[1].abstained and not x[1].verified and not x[1].candidate
                        for x in (infeasible, upstream))

    bad = [call(lib, feasible_slew, live, expected_slew=identity(lib, feasible_slew) + 1),
           call(lib, feasible_slew, live, expected_live=identity(lib, live) + 1),
           call(lib, feasible_slew, live, sample_time=live.sample_time + 1)]
    for field in ("candidate", "context_identity", "embodiment", "space", "live_state", "current_clock"):
        altered = clone(feasible_slew); setattr(altered, field, getattr(altered, field) + 1)
        bad.append(call(lib, altered, live))
    malformed_slew = clone(feasible_slew); malformed_slew.accepted = 0
    malformed_live = clone(live); malformed_live.accepted = 0
    bad += [call(lib, malformed_slew, live), call(lib, feasible_slew, malformed_live),
            call(lib, feasible_slew, live, mutate=lambda q: setattr(q, "join_id", 0)),
            call(lib, feasible_slew, live, mutate=lambda q: setattr(q, "reserved0", 1))]
    refusal_ok = all(rejected(x) for x in bad)

    q = Req(C.sizeof(Req), 109, 1, 1, 0, 0, 1, 2, 3, identity(lib, feasible_slew),
            identity(lib, live), live.sample_time, C.pointer(feasible_slew), C.pointer(live))
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before_alias = bytes(shared)
    alias_rc = lib.wm_join_verified_clock_lineage(C.byref(q), C.cast(shared, C.POINTER(Cert)),
                                                   C.cast(shared, C.POINTER(Summary)))
    alias_ok = alias_rc == 7 and bytes(shared) == before_alias
    deterministic = bytes(good[1]) == bytes(call(lib, feasible_slew, live)[1])
    authority = not any((good[2].limiter, good[2].controller, good[2].runtime, good[2].hardware,
                         good[2].execution, good[2].policy, good[2].safety))
    metadata = json.loads((R / "build-round445/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round445"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "matching_feasible_receipts_verify_exact_identities": verified_ok,
        "slew_or_live_abstention_remains_abstention": abstention_ok,
        "cross_lineage_hash_structure_zero_reserved_and_alias_reject_atomically": refusal_ok and alias_ok,
        "deterministic_receipt": deterministic,
        "limiter_controller_policy_runtime_hardware_safety_execution_denied": authority,
        "package_metadata_abi109": metadata.get("package_version") == "1.9.0" and metadata.get("verified_clock_lineage_join_abi_version") == 109,
        "native_suite_112_of_112": suite.returncode == 0 and count == 112,
    }
    report = {"round": 445, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "refusal_codes": [x[0] for x in bad], "alias_code": alias_rc,
              "sample_time_boundary": "ABI108 carries duration, not absolute time; the join checks a caller-declared slew sample time against ABI104 and does not prove historical computation time",
              "native_tests": f"{count}/112", "execution_authorized": False, "project_complete": False}
    (R / "data/round-445-verified-clock-lineage-join.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2)); return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
