"""Focused logical ABI104 robust live-state revalidation verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round440/Release/worldmodel_action_filter.dll"

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

f = load("r439_for_440", "439_robust_proposal_freshness_harness.py")
Freshness = f.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal", "revision", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "revalidation_id", "provenance", "episode", "state_identity",
                  "observation", "clock", "sample_time", "freshness_identity")]
    _fields_ += [("freshness", C.POINTER(Freshness))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "revalidated", "abstained", "revision",
                 "episode_match", "state_match", "observation_nondecreasing", "clock_match",
                 "time_match", "upstream_current", "reserved")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "revalidation_id", "provenance", "episode", "state_identity",
                  "observation", "clock", "sample_time", "freshness_identity", "freshness_id",
                  "candidate", "context_identity", "objective", "constraints", "embodiment", "space")]
    _fields_ += [("freshness", Freshness)]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "revalidated", "abstained", "proposal",
                 "episode_match", "state_match", "observation_nondecreasing", "clock_match",
                 "time_match", "upstream_current", "runtime", "hardware", "execution",
                 "selection", "ranking", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("revalidation_id", "episode", "state_identity", "observation", "clock",
                  "sample_time", "candidate")]

def identity(lib, x): return f.identity(lib, x)

def call(lib, fresh, live=None, expected=None, mutate=None):
    live = live or (fresh.episode, fresh.state_identity, fresh.observation,
                    fresh.observation_clock, fresh.evaluation_time)
    expected = identity(lib, fresh) if expected is None else expected
    req = Req(C.sizeof(Req), 104, 1, 1, 0, 0, 44001, 44002, 44003,
              live[0], live[1], live[2], live[3], live[4], expected, C.pointer(fresh))
    if mutate: mutate(req)
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_revalidate_robust_live_state(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(x): return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]
def clone(x): return type(x).from_buffer_copy(bytes(x))

def main():
    lib = C.CDLL(str(DLL)); lib.wm_revalidate_robust_live_state.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = f.p.f.p.r435.parents(lib)
    base_call = f.p.f.p.r435.call(lib, expectation, chance, cvar, tree); assert base_call[0] == 0
    base = base_call[1]
    best = f.p.f.p.candidate(base, 1, (.1, .2), (.2, .3), 4)
    worse = f.p.f.p.candidate(base, 2, (.5, .6), (.7, .8), 6)
    unique_frontier = f.p.f.invoke(lib, [best, worse])[1]
    proposal = f.p.call(lib, unique_frontier)[1]
    current = f.call(lib, proposal, (100, 110, 10))[1]
    stale = f.call(lib, proposal, (100, 111, 10))[1]

    exact = call(lib, current)
    later_observation = call(lib, current, (current.episode, current.state_identity,
                                             current.observation + 1, current.observation_clock,
                                             current.evaluation_time))
    success = all(x[0] == 0 and x[1].status == 1 and x[1].revalidated and
                  x[1].candidate == proposal.candidate and x[1].freshness_identity == identity(lib, current)
                  for x in (exact, later_observation))
    predicates = []
    fields = [(current.episode + 1, current.state_identity, current.observation,
               current.observation_clock, current.evaluation_time),
              (current.episode, current.state_identity + 1, current.observation,
               current.observation_clock, current.evaluation_time),
              (current.episode, current.state_identity, current.observation - 1,
               current.observation_clock, current.evaluation_time),
              (current.episode, current.state_identity, current.observation,
               current.observation_clock + 1, current.evaluation_time),
              (current.episode, current.state_identity, current.observation,
               current.observation_clock, current.evaluation_time + 1)]
    expected_flags = [(0,1,1,1,1), (1,0,1,1,1), (1,1,0,1,1), (1,1,1,0,1), (1,1,1,1,0)]
    for live, flags in zip(fields, expected_flags):
        result = call(lib, current, live); predicates.append(
            result[0] == 0 and result[1].status == 2 and result[1].abstained and not result[1].candidate and
            tuple(getattr(result[1], x) for x in ("episode_match", "state_match",
                  "observation_nondecreasing", "clock_match", "time_match")) == flags)
    upstream = call(lib, stale)
    abstention = all(predicates) and upstream[0] == 0 and upstream[1].status == 2 and not upstream[1].upstream_current

    maximum = (1 << 64) - 1
    bad = [call(lib, current, expected=identity(lib, current) + 1),
           call(lib, current, (current.episode, current.state_identity, maximum,
                               current.observation_clock, current.evaluation_time))]
    for field in ("evidence", "revalidation_id", "provenance", "episode", "state_identity",
                  "observation", "clock"):
        bad.append(call(lib, current, mutate=lambda r, field=field: setattr(r, field, 0)))
    for field, value in (("accepted", 0), ("current", 0), ("abstained", 1),
                         ("candidate", 0), ("proposal_identity", 0), ("reserved0", 1)):
        x = clone(current); setattr(x, field, value); bad.append(call(lib, x))
    refusal = all(rejected(x) for x in bad)

    req = Req(C.sizeof(Req), 104, 1, 1, 0, 0, 44001, 44002, 44003, current.episode,
              current.state_identity, current.observation, current.observation_clock,
              current.evaluation_time, identity(lib, current), C.pointer(current))
    shared = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary))); before_alias = bytes(shared)
    alias_rc = lib.wm_revalidate_robust_live_state(C.byref(req), C.cast(shared, C.POINTER(Cert)),
                                                   C.cast(shared, C.POINTER(Summary)))
    alias = alias_rc == 7 and bytes(shared) == before_alias
    deterministic = bytes(exact[1]) == bytes(call(lib, current)[1])
    authority = not any((exact[2].runtime, exact[2].hardware, exact[2].execution,
                         exact[2].selection, exact[2].ranking, exact[2].policy, exact[2].safety))
    metadata = json.loads((R / "build-round440/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round440"), "-C", "Release",
                            "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "exact_and_nondecreasing_live_observations_preserve_full_lineage": success,
        "every_match_predicate_and_upstream_abstention_is_exposed": abstention,
        "stale_zero_malformed_sequence_sentinel_and_alias_reject_atomically": refusal and alias,
        "deterministic_content_receipt": deterministic,
        "selection_ranking_policy_runtime_hardware_safety_execution_denied": authority,
        "package_metadata_abi104": metadata.get("package_version") == "1.4.0" and metadata.get("robust_live_state_revalidation_abi_version") == 104,
        "native_suite_107_of_107": suite.returncode == 0 and count == 107,
    }
    report = {"round": 440, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
              "maximum_observation_id_reserved": maximum, "native_tests": f"{count}/107",
              "execution_authorized": False, "project_complete": False}
    (R / "data/round-440-robust-live-state-revalidation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
