"""Focused logical ABI103 robust proposal freshness verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round439/Release/worldmodel_action_filter.dll"

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

p = load("r438_for_439", "438_unique_robust_proposal_harness.py")
Proposal = p.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal_only", "revision", "time_unit", "reserved")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "freshness_id", "provenance", "episode", "state_identity",
                  "observation", "observation_clock", "observation_time", "evaluation_time",
                  "maximum_age", "proposal_identity")]
    _fields_ += [("proposal", C.POINTER(Proposal))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "current", "abstained", "revision",
                 "time_unit", "clock_match", "upstream_proposed", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "freshness_id", "provenance", "episode", "state_identity",
                  "observation", "observation_clock", "observation_time", "evaluation_time",
                  "maximum_age", "age", "proposal_identity", "proposal_id", "candidate",
                  "context_identity", "objective", "constraints", "embodiment", "space",
                  "proposal_clock")]
    _fields_ += [("proposal", Proposal)]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "current", "abstained", "proposal_only",
                 "time_unit", "clock_match", "upstream_proposed", "runtime", "hardware",
                 "execution", "selection", "ranking", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("freshness_id", "episode", "state_identity", "observation",
                  "observation_clock", "age", "candidate")]

def identity(lib, x): return p.identity(lib, x)

def call(lib, proposal, times=(100, 110, 10), clock=None, expected=None, mutate=None):
    clock = proposal.clock if clock is None else clock
    expected = identity(lib, proposal) if expected is None else expected
    req = Req(C.sizeof(Req), 103, 1, 1, 1, 0, 43901, 43902, 43903, 43904, 43905,
              43906, clock, times[0], times[1], times[2], expected, C.pointer(proposal))
    if mutate: mutate(req)
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_bind_robust_proposal_freshness(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(x): return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]
def clone(x): return type(x).from_buffer_copy(bytes(x))

def main():
    lib = C.CDLL(str(DLL)); lib.wm_bind_robust_proposal_freshness.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = p.f.p.r435.parents(lib)
    base_call = p.f.p.r435.call(lib, expectation, chance, cvar, tree); assert base_call[0] == 0
    base = base_call[1]
    best = p.f.p.candidate(base, 1, (.1, .2), (.2, .3), 4)
    worse = p.f.p.candidate(base, 2, (.5, .6), (.7, .8), 6)
    crossed = p.f.p.candidate(base, 3, (.5, .6), (.1, .15), 5)
    unique_frontier = p.f.invoke(lib, [best, worse])[1]
    multiple_frontier = p.f.invoke(lib, [best, crossed])[1]
    proposed = p.call(lib, unique_frontier)[1]
    upstream_abstention = p.call(lib, multiple_frontier)[1]

    initial = call(lib, proposed, (100, 100, 10))
    boundary = call(lib, proposed, (100, 110, 10))
    current_ok = all(x[0] == 0 and x[1].status == 1 and x[1].current == 1 and
                     x[1].candidate == proposed.candidate and x[1].state_identity == 43905 and
                     x[1].observation == 43906 and x[1].proposal_identity == identity(lib, proposed)
                     for x in (initial, boundary)) and boundary[1].age == 10
    stale = call(lib, proposed, (100, 111, 10))
    mismatch = call(lib, proposed, (100, 101, 10), clock=proposed.clock + 1)
    upstream = call(lib, upstream_abstention, (100, 100, 10))
    abstention_ok = (stale[0] == mismatch[0] == upstream[0] == 0 and
                     all(x[1].status == 2 and x[1].abstained == 1 and not x[1].current and
                         not x[1].candidate for x in (stale, mismatch, upstream)) and
                     stale[1].age == 11 and not mismatch[1].clock_match and
                     not upstream[1].upstream_proposed)

    bad = [call(lib, proposed, (101, 100, 10)),
           call(lib, proposed, ((1 << 64) - 5, (1 << 64) - 1, 10)),
           call(lib, proposed, expected=identity(lib, proposed) + 1)]
    for field in ("evidence", "freshness_id", "provenance", "episode", "state_identity",
                  "observation", "observation_clock"):
        bad.append(call(lib, proposed, mutate=lambda r, field=field: setattr(r, field, 0)))
    malformed = []
    for field, value in (("accepted", 0), ("proposed", 0), ("abstained", 1),
                         ("candidate", 0), ("context_identity", 0), ("reserved0", 1)):
        x = clone(proposed); setattr(x, field, value); malformed.append(call(lib, x))
    bad.extend(malformed)
    refusal_ok = all(rejected(x) for x in bad)

    req = Req(C.sizeof(Req), 103, 1, 1, 1, 0, 43901, 43902, 43903, 43904, 43905,
              43906, proposed.clock, 100, 110, 10, identity(lib, proposed), C.pointer(proposed))
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary))); before_alias = bytes(shared)
    alias_rc = lib.wm_bind_robust_proposal_freshness(C.byref(req), C.cast(shared, C.POINTER(Cert)),
                                                     C.cast(shared, C.POINTER(Summary)))
    alias_ok = alias_rc == 7 and bytes(shared) == before_alias
    deterministic = bytes(boundary[1]) == bytes(call(lib, proposed, (100, 110, 10))[1])
    authority = not any((boundary[2].runtime, boundary[2].hardware, boundary[2].execution,
                         boundary[2].selection, boundary[2].ranking, boundary[2].policy, boundary[2].safety))
    integer_time = all(t is not C.c_double and t is not C.c_float for _, t in Req._fields_ + Cert._fields_)
    metadata = json.loads((R / "build-round439/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round439"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "initial_and_exact_boundary_age_are_current_and_identity_bound": current_ok,
        "stale_clock_mismatch_and_upstream_abstention_abstain": abstention_ok,
        "time_reversal_overflow_zero_stale_malformed_and_alias_reject_atomically": refusal_ok and alias_ok,
        "deterministic_integer_only_without_wall_clock_reads": deterministic and integer_time,
        "selection_ranking_policy_runtime_hardware_safety_execution_denied": authority,
        "package_metadata_abi103": metadata.get("package_version") == "1.3.0" and metadata.get("robust_proposal_freshness_abi_version") == 103,
        "native_suite_106_of_106": suite.returncode == 0 and count == 106,
    }
    report = {"round": 439, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "time_source": "caller-supplied monotonic integer ticks", "native_tests": f"{count}/106",
              "execution_authorized": False, "project_complete": False}
    (R / "data/round-439-robust-proposal-freshness.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
