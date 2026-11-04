"""Focused logical ABI106 robust embodiment axis mapping verifier."""
import ctypes as C
import importlib.util
import json
import math
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round442/Release/worldmodel_action_filter.dll"
MAX = 32

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

p = load("r441_for_442", "441_robust_typed_action_proposal_harness.py")
Action = p.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "proposal", "revision", "count", "reserved0", "reserved1", "reserved2")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "mapping_id", "provenance", "schema", "calibration",
                  "action_identity", "candidate", "source_embodiment", "source_space",
                  "target_embodiment", "target_space")]
    _fields_ += [("source_axes", C.c_uint64 * MAX), ("target_axes", C.c_uint64 * MAX),
                 ("signs", C.c_int32 * MAX), ("action", C.POINTER(Action))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "valid", "abstained", "revision",
                 "mode", "count", "reserved")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "mapping_id", "provenance", "schema", "calibration",
                  "action_identity", "action_id", "candidate", "context_identity",
                  "source_embodiment", "source_space", "target_embodiment", "target_space",
                  "live_state_identity")]
    _fields_ += [("source_axes", C.c_uint64 * MAX), ("target_axes", C.c_uint64 * MAX),
                 ("signs", C.c_int32 * MAX), ("units", C.c_uint32 * MAX),
                 ("values", C.c_double * MAX), ("lowers", C.c_double * MAX),
                 ("uppers", C.c_double * MAX)]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "valid", "abstained", "proposal",
                 "mode", "count", "controller", "runtime", "hardware", "execution", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("mapping_id", "candidate", "source_embodiment", "target_embodiment",
                  "source_space", "target_space", "live_state_identity")]

def identity(lib, x): return p.identity(lib, x)

def call(lib, action, targets=None, signs=None, expected=None, candidate=None,
         source_embodiment=None, source_space=None, target_embodiment=55001, target_space=55002,
         count=None, mutate=None):
    count = action.count if count is None else count
    expected = identity(lib, action) if expected is None else expected
    candidate = action.candidate if candidate is None else candidate
    source_embodiment = action.embodiment if source_embodiment is None else source_embodiment
    source_space = action.space if source_space is None else source_space
    targets = targets if targets is not None else [100 + i for i in range(count)]
    signs = signs if signs is not None else [1] * count
    req = Req(); req.size, req.abi, req.proposal, req.revision, req.count = C.sizeof(Req), 106, 1, 1, count
    req.evidence, req.mapping_id, req.provenance, req.schema, req.calibration = 44201,44202,44203,44204,44205
    req.action_identity, req.candidate = expected, candidate
    req.source_embodiment, req.source_space = source_embodiment, source_space
    req.target_embodiment, req.target_space = target_embodiment, target_space
    for i in range(count):
        req.source_axes[i], req.target_axes[i], req.signs[i] = action.axes[i], targets[i], signs[i]
    req.action = C.pointer(action)
    if mutate: mutate(req)
    cert, summary = Cert(), Summary()
    C.memset(C.byref(cert), 0xA5, C.sizeof(cert)); C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(cert), bytes(summary)
    rc = lib.wm_map_robust_embodiment_axes(C.byref(req), C.byref(cert), C.byref(summary))
    return rc, cert, summary, before

def rejected(x): return x[0] != 0 and bytes(x[1]) == x[3][0] and bytes(x[2]) == x[3][1]
def clone(x): return type(x).from_buffer_copy(bytes(x))

def main():
    lib = C.CDLL(str(DLL)); lib.wm_map_robust_embodiment_axes.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = p.r.f.p.f.p.r435.parents(lib)
    base_call = p.r.f.p.f.p.r435.call(lib, expectation, chance, cvar, tree); assert base_call[0] == 0
    base = base_call[1]
    best = p.r.f.p.f.p.candidate(base, 1, (.1,.2), (.2,.3), 4)
    worse = p.r.f.p.f.p.candidate(base, 2, (.5,.6), (.7,.8), 6)
    frontier = p.r.f.p.f.invoke(lib, [best,worse])[1]
    proposal = p.r.f.p.call(lib, frontier)[1]
    fresh = p.r.f.call(lib, proposal, (100,110,10))[1]
    live = p.r.call(lib, fresh)[1]
    stale_live = p.r.call(lib, p.r.f.call(lib, proposal, (100,111,10))[1])[1]
    fixtures = [(1,[1,2],[.1,-.2],[-1.,-1.],[1.,1.]),
                (2,[3,4],[.2,-.3],[-2.,-2.],[2.,2.]),
                (3,[5,5],[1.,-1.],[-5.,-5.],[5.,5.]),
                (4,[6],[.4],[0.],[1.])]
    actions = [p.call(lib, live, *x)[1] for x in fixtures]
    identity_results = [call(lib, a, list(a.axes[:a.count]), [1]*a.count) for a in actions]
    transformed = []
    for a in actions:
        targets = list(reversed([200+i for i in range(a.count)]))
        signs = [-1 if i % 2 == 0 else 1 for i in range(a.count)]
        transformed.append((a, targets, signs, call(lib, a, targets, signs)))
    identity_ok = all(x[0] == 0 and list(x[1].values[:x[1].count]) == list(a.values[:a.count])
                      for a,x in zip(actions, identity_results))
    transform_ok = True
    for a, targets, signs, result in transformed:
        transform_ok &= result[0] == 0 and result[1].valid and list(result[1].target_axes[:result[1].count]) == sorted(targets)
        by_target = sorted(zip(targets, signs, range(a.count)))
        for k, (_, sign, source) in enumerate(by_target):
            transform_ok &= result[1].values[k] == sign*a.values[source]
            transform_ok &= result[1].lowers[k] == (a.lowers[source] if sign > 0 else -a.uppers[source])
            transform_ok &= result[1].uppers[k] == (a.uppers[source] if sign > 0 else -a.lowers[source])
            transform_ok &= result[1].units[k] == a.units[source]

    abstaining_action = p.call(lib, stale_live, 0, candidate=0)[1]
    abstention = call(lib, abstaining_action, [], [], candidate=0)
    abstention_ok = abstention[0] == 0 and abstention[1].abstained and not abstention[1].count

    a = actions[0]
    bad = [call(lib,a,expected=identity(lib,a)+1), call(lib,a,candidate=a.candidate+1),
           call(lib,a,source_embodiment=a.embodiment+1), call(lib,a,source_space=a.space+1),
           call(lib,a,target_embodiment=0), call(lib,a,target_space=0),
           call(lib,a,count=1), call(lib,a,[100,100],[1,1]), call(lib,a,[100,101],[0,1]),
           call(lib,a,[100,101],[2,1]), call(lib,abstaining_action,[100],[1],candidate=0,count=1)]
    bad.append(call(lib,a,mutate=lambda q:q.source_axes.__setitem__(0,q.source_axes[0]+1)))
    bad.append(call(lib,a,mutate=lambda q:(q.source_axes.__setitem__(q.count,99),q.target_axes.__setitem__(q.count,199),q.signs.__setitem__(q.count,1))))
    nonfinite = clone(a); nonfinite.values[0] = math.nan; bad.append(call(lib,nonfinite))
    malformed = clone(a); malformed.materialized = 0; bad.append(call(lib,malformed))
    refusal_ok = all(rejected(x) for x in bad)

    req = Req(); req.size,req.abi,req.proposal,req.revision,req.count=C.sizeof(Req),106,1,1,a.count
    req.evidence,req.mapping_id,req.provenance,req.schema,req.calibration=1,2,3,4,5
    req.action_identity,req.candidate,req.source_embodiment,req.source_space=identity(lib,a),a.candidate,a.embodiment,a.space
    req.target_embodiment,req.target_space=6,7
    for i in range(a.count): req.source_axes[i],req.target_axes[i],req.signs[i]=a.axes[i],100+i,1
    req.action=C.pointer(a)
    shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary))); before_alias=bytes(shared)
    alias_rc=lib.wm_map_robust_embodiment_axes(C.byref(req),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
    alias_ok=alias_rc==7 and bytes(shared)==before_alias
    deterministic=bytes(identity_results[0][1])==bytes(call(lib,actions[0],list(actions[0].axes[:actions[0].count]),[1]*actions[0].count)[1])
    authority=not any((identity_results[0][2].controller,identity_results[0][2].runtime,identity_results[0][2].hardware,
                       identity_results[0][2].execution,identity_results[0][2].policy,identity_results[0][2].safety))
    metadata=json.loads((R/"build-round442/worldmodel-action-filter-metadata.json").read_text())
    suite=subprocess.run(["ctest","--test-dir",str(R/"build-round442"),"-C","Release","--output-on-failure"],capture_output=True,text=True)
    count=suite.stdout.count("   Passed")
    gates={
      "identity_permutation_and_sign_reversal_cover_all_modes":identity_ok and transform_ok,
      "upstream_abstention_remains_structurally_empty":abstention_ok,
      "bijection_sign_lineage_tail_nonfinite_malformed_alias_reject_atomically":refusal_ok and alias_ok,
      "deterministic_canonical_target_axis_receipt":deterministic,
      "controller_policy_runtime_hardware_safety_execution_denied":authority,
      "package_metadata_abi106":metadata.get("package_version")=="1.6.0" and metadata.get("robust_embodiment_axis_mapping_abi_version")==106,
      "native_suite_109_of_109":suite.returncode==0 and count==109}
    report={"round":442,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,
            "sign_transform":"value'=s*value; bounds'=bounds if s=+1 else [-upper,-lower]",
            "native_tests":f"{count}/109","execution_authorized":False,"project_complete":False}
    (R/"data/round-442-robust-embodiment-axis-mapping.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"]=="PASS" else 1

if __name__=="__main__": raise SystemExit(main())
