"""Focused logical ABI105 robust typed action proposal verifier."""
import ctypes as C
import importlib.util
import json
import math
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round441/Release/worldmodel_action_filter.dll"
MAX = 32

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

r = load("r440_for_441", "440_robust_live_state_revalidation_harness.py")
Revalidation = r.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal", "revision", "mode", "count", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "action_id", "provenance", "schema", "revalidation_identity",
                  "candidate", "embodiment", "space")]
    _fields_ += [("axes", C.c_uint64 * MAX), ("units", C.c_uint32 * MAX),
                 ("values", C.c_double * MAX), ("lowers", C.c_double * MAX),
                 ("uppers", C.c_double * MAX), ("revalidation", C.POINTER(Revalidation))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "materialized", "abstained",
                 "revision", "mode", "count", "reserved")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "action_id", "provenance", "schema", "revalidation_identity",
                  "revalidation_id", "candidate", "context_identity", "embodiment", "space",
                  "live_state_identity")]
    _fields_ += [("axes", C.c_uint64 * MAX), ("units", C.c_uint32 * MAX),
                 ("values", C.c_double * MAX), ("lowers", C.c_double * MAX),
                 ("uppers", C.c_double * MAX)]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "materialized", "abstained", "proposal",
                 "mode", "count", "controller", "runtime", "hardware", "execution", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("action_id", "candidate", "embodiment", "space", "live_state_identity")]

def identity(lib, x): return r.identity(lib, x)

def call(lib, revalidation, mode, units=(), values=(), lowers=(), uppers=(), axes=None,
         expected=None, candidate=None, embodiment=None, space=None, mutate=None):
    expected = identity(lib, revalidation) if expected is None else expected
    candidate = revalidation.candidate if candidate is None else candidate
    embodiment = revalidation.embodiment if embodiment is None else embodiment
    space = revalidation.space if space is None else space
    req = Req(); req.size, req.abi, req.proposal, req.revision = C.sizeof(Req), 105, 1, 1
    req.mode, req.count = mode, len(values)
    req.evidence, req.action_id, req.provenance, req.schema = 44101, 44102, 44103, 44104
    req.revalidation_identity, req.candidate, req.embodiment, req.space = expected, candidate, embodiment, space
    axes = axes or list(range(1, len(values) + 1))
    for i in range(len(values)):
        req.axes[i], req.units[i], req.values[i], req.lowers[i], req.uppers[i] = (
            axes[i], units[i], values[i], lowers[i], uppers[i])
    req.revalidation = C.pointer(revalidation)
    if mutate: mutate(req)
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_materialize_robust_typed_action_proposal(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(x): return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]
def clone(x): return type(x).from_buffer_copy(bytes(x))

def main():
    lib = C.CDLL(str(DLL)); lib.wm_materialize_robust_typed_action_proposal.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = r.f.p.f.p.r435.parents(lib)
    base_call = r.f.p.f.p.r435.call(lib, expectation, chance, cvar, tree); assert base_call[0] == 0
    base = base_call[1]
    best = r.f.p.f.p.candidate(base, 1, (.1, .2), (.2, .3), 4)
    worse = r.f.p.f.p.candidate(base, 2, (.5, .6), (.7, .8), 6)
    frontier = r.f.p.f.invoke(lib, [best, worse])[1]
    proposal = r.f.p.call(lib, frontier)[1]
    fresh = r.f.call(lib, proposal, (100, 110, 10))[1]
    live = r.call(lib, fresh)[1]
    stale_live = r.call(lib, r.f.call(lib, proposal, (100, 111, 10))[1])[1]

    fixtures = [(1, [1, 2], [.1, -.2], [-1., -1.], [1., 1.]),
                (2, [3, 4], [.2, -.3], [-2., -2.], [2., 2.]),
                (3, [5, 5], [1., -1.], [-5., -5.], [5., 5.]),
                (4, [6], [.4], [0.], [1.])]
    results = [call(lib, live, mode, units, values, lows, highs)
               for mode, units, values, lows, highs in fixtures]
    modes_ok = all(x[0] == 0 and x[1].status == 1 and x[1].materialized and
                   x[1].mode == fixture[0] and x[1].count == len(fixture[2]) and
                   x[1].candidate == live.candidate and x[1].revalidation_identity == identity(lib, live) and
                   list(x[1].values[:x[1].count]) == fixture[2]
                   for x, fixture in zip(results, fixtures))
    abstention = call(lib, stale_live, 0, candidate=0)
    abstention_ok = abstention[0] == 0 and abstention[1].status == 2 and abstention[1].abstained and not abstention[1].count

    good = fixtures[0]
    bad = [call(lib, live, *good[0:2], values=good[2], lowers=good[3], uppers=good[4], expected=identity(lib, live)+1),
           call(lib, live, good[0], good[1], good[2], good[3], good[4], candidate=live.candidate+1),
           call(lib, live, good[0], good[1], good[2], good[3], good[4], embodiment=live.embodiment+1),
           call(lib, live, good[0], good[1], good[2], good[3], good[4], space=live.space+1),
           call(lib, live, 0, good[1], good[2], good[3], good[4]),
           call(lib, live, 5, good[1], good[2], good[3], good[4]),
           call(lib, live, 1, [5, 5], good[2], good[3], good[4]),
           call(lib, live, 1, good[1], good[2], good[3], good[4], axes=[1, 1]),
           call(lib, live, 1, good[1], [2., 0.], good[3], good[4]),
           call(lib, live, 1, good[1], good[2], [1., -1.], [0., 1.]),
           call(lib, live, 4, [6, 6], [.2, .3], [0., 0.], [1., 1.]),
           call(lib, live, 4, [6], [.2], [-.1], [1.]),
           call(lib, stale_live, 1, [1], [.1], [-1.], [1.], candidate=0)]
    for field in ("values", "lowers", "uppers"):
        vals, lows, highs = list(good[2]), list(good[3]), list(good[4])
        {"values": vals, "lowers": lows, "uppers": highs}[field][0] = math.nan
        bad.append(call(lib, live, 1, good[1], vals, lows, highs))
    hidden = lambda q: (q.axes.__setitem__(q.count, 99), q.units.__setitem__(q.count, 1))
    bad.append(call(lib, live, 1, good[1], good[2], good[3], good[4], mutate=hidden))
    malformed = clone(live); malformed.revalidated = 0; bad.append(call(lib, malformed, 1, good[1], good[2], good[3], good[4]))
    refusal_ok = all(rejected(x) for x in bad)

    req_result = results[0]
    req = Req(); req.size, req.abi, req.proposal, req.revision = C.sizeof(Req), 105, 1, 1
    req.mode, req.count = 1, 1; req.evidence, req.action_id, req.provenance, req.schema = 1,2,3,4
    req.revalidation_identity, req.candidate, req.embodiment, req.space = identity(lib, live), live.candidate, live.embodiment, live.space
    req.axes[0], req.units[0], req.values[0], req.lowers[0], req.uppers[0] = 1,1,0.,-1.,1.
    req.revalidation = C.pointer(live)
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary))); before_alias = bytes(shared)
    alias_rc = lib.wm_materialize_robust_typed_action_proposal(C.byref(req), C.cast(shared, C.POINTER(Cert)), C.cast(shared, C.POINTER(Summary)))
    alias_ok = alias_rc == 7 and bytes(shared) == before_alias
    deterministic = bytes(req_result[1]) == bytes(call(lib, live, *fixtures[0])[1])
    authority = not any((req_result[2].controller, req_result[2].runtime, req_result[2].hardware,
                         req_result[2].execution, req_result[2].policy, req_result[2].safety))
    metadata = json.loads((R / "build-round441/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round441"), "-C", "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "four_modes_preserve_candidate_state_and_revalidation_lineage": modes_ok,
        "upstream_abstention_emits_structurally_empty_action": abstention_ok,
        "bounds_units_axes_nonfinite_mismatch_hidden_malformed_alias_reject_atomically": refusal_ok and alias_ok,
        "deterministic_typed_receipt": deterministic,
        "controller_policy_runtime_hardware_safety_execution_denied": authority,
        "package_metadata_abi105": metadata.get("package_version") == "1.5.0" and metadata.get("robust_typed_action_proposal_abi_version") == 105,
        "native_suite_108_of_108": suite.returncode == 0 and count == 108,
    }
    report = {"round": 441, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "modes": ["joint_position", "joint_velocity", "joint_torque", "gripper_normalized"],
              "native_tests": f"{count}/108", "execution_authorized": False, "project_complete": False}
    (R / "data/round-441-robust-typed-action-proposal.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
