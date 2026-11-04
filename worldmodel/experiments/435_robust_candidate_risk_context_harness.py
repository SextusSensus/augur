"""Focused logical ABI99 robust candidate-risk context verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round435/Release/worldmodel_action_filter.dll"
Q = 6

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

re = load("r432_for_435", "432_distributionally_robust_expectation_harness.py")
rc = load("r433_for_435", "433_distributionally_robust_chance_harness.py")
rv = load("r434_for_435", "434_distributionally_robust_cvar_harness.py")
Tree = re.a.m.t.Cert

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in ("size", "abi", "proposal", "revision")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "context", "provenance", "objective", "constraints",
                  "alpha_num", "alpha_den", "expectation_identity", "chance_identity",
                  "cvar_identity", "tree_identity")]
    _fields_ += [("expectation", C.POINTER(re.Cert)), ("chance", C.POINTER(rc.Cert)),
                 ("cvar", C.POINTER(rv.Cert)), ("tree", C.POINTER(Tree))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "valid", "revision", "leaf_count",
                 "quantity_count", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "context", "provenance", "objective", "constraints",
                  "expectation", "expectation_identity", "chance", "chance_identity",
                  "cvar", "cvar_identity", "ambiguity", "ambiguity_identity", "outcome",
                  "outcome_identity", "measure", "measure_identity", "tree", "tree_identity",
                  "tree_provenance", "candidate", "embodiment", "space", "clock",
                  "common_den", "alpha_num", "alpha_den")]
    _fields_ += [(z, C.c_double) for z in
                 ("expected_lower", "expected_upper", "cvar_lower", "cvar_upper")]
    _fields_ += [(z, C.c_uint64 * Q) for z in
                 ("certain_lower", "certain_upper", "possible_lower", "possible_upper")]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "valid", "proposal", "runtime",
                 "hardware", "execution", "comparison", "ranking", "selection", "policy",
                 "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("context", "objective", "constraints", "candidate", "embodiment", "space")]

def identity(lib, value): return re.identity(lib, value)

def tree_identity(lib, tree):
    result = C.c_uint64()
    lib.wm_digest_canonical_hybrid_scenario_tree.restype = C.c_uint32
    assert lib.wm_digest_canonical_hybrid_scenario_tree(C.byref(tree), C.byref(result)) == 0
    return result.value

def call(lib, expectation, chance, cvar, tree, objective=9901, constraints=9902,
         alpha=(3, 5), identities=None):
    values = identities or (identity(lib, expectation), identity(lib, chance),
                            identity(lib, cvar), tree_identity(lib, tree))
    request = Req(C.sizeof(Req), 99, 1, 1, 435, 9903, 9904, objective, constraints,
                  alpha[0], alpha[1], *values, C.pointer(expectation), C.pointer(chance),
                  C.pointer(cvar), C.pointer(tree))
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc_value = lib.wm_validate_robust_candidate_risk_context(
        C.byref(request), C.byref(certificate), C.byref(summary))
    return rc_value, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def parents(lib):
    measure, measure_keep = re.a.parent(lib)
    outcome_measure = re.o.p.Cert.from_buffer_copy(bytes(measure))
    rows = re.o.rows(outcome_measure)
    leaves = sorted(measure.leaves[:measure.leaf_count])
    intervals = [(0.2, 0.3), (0.6, 0.7), (0.9, 1.0)]
    for row in rows:
        if row.kind == 6:
            row.direction = 1
            row.lower, row.upper = intervals[leaves.index(row.leaf)]
            row.limit = 2.0
    outcomes = re.o.call(lib, outcome_measure, rows)[1]
    masses = {measure.leaves[i]: (measure.leaf_nums[i], measure.leaf_dens[i])
              for i in range(measure.leaf_count)}
    bounds = [(leaf, 1, 20, 3, 20) if fraction == (1, 10) else
              (leaf, 1, 5, 2, 5) if fraction == (3, 10) else
              (leaf, 1, 2, 7, 10) for leaf, fraction in masses.items()]
    ambiguity = re.a.call(lib, measure, bounds)[1]
    expectation = re.call(lib, ambiguity, outcomes)[1]
    chance_ambiguity = rc.x.a.Cert.from_buffer_copy(bytes(ambiguity))
    chance_outcomes = rc.x.o.Cert.from_buffer_copy(bytes(outcomes))
    chance = rc.call(lib, chance_ambiguity, chance_outcomes)[1]
    cvar_ambiguity = rv.x.a.Cert.from_buffer_copy(bytes(ambiguity))
    cvar_outcomes = rv.x.o.Cert.from_buffer_copy(bytes(outcomes))
    cvar = rv.call(lib, cvar_ambiguity, cvar_outcomes, (3, 5))[1]
    tree = re.a.m.t.fixture(lib)[0]
    assert tree.tree == measure.tree == expectation.tree
    return expectation, chance, cvar, tree, (measure, rows, outcomes, ambiguity, bounds)

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_validate_robust_candidate_risk_context.restype = C.c_uint32
    expectation, chance, cvar, tree, keep = parents(lib)
    good = call(lib, expectation, chance, cvar, tree)
    derived = (good[0] == 0 and good[1].valid and
               (good[1].candidate, good[1].embodiment, good[1].space, good[1].clock) ==
               (tree.candidate, tree.embodiment, tree.space, tree.clock) and
               good[1].expected_lower == expectation.lowers[5] and
               good[1].expected_upper == expectation.uppers[5] and
               good[1].cvar_lower == cvar.cvar_lower and good[1].cvar_upper == cvar.cvar_upper and
               list(good[1].possible_upper) == list(chance.possible_upper))
    exact_chance = all(getattr(good[1], field)[q] == getattr(chance, field)[q]
                       for field in ("certain_lower", "certain_upper", "possible_lower",
                                     "possible_upper") for q in range(Q))
    deterministic = bytes(good[1]) == bytes(call(lib, expectation, chance, cvar, tree)[1])
    authority = not any((good[2].runtime, good[2].hardware, good[2].execution,
                         good[2].comparison, good[2].ranking, good[2].selection,
                         good[2].policy, good[2].safety))

    bad = [call(lib, expectation, chance, cvar, tree, 0, 9902),
           call(lib, expectation, chance, cvar, tree, 9901, 0),
           call(lib, expectation, chance, cvar, tree, 9901, 9901),
           call(lib, expectation, chance, cvar, tree, alpha=(1, 2))]
    identities = [identity(lib, expectation), identity(lib, chance), identity(lib, cvar),
                  tree_identity(lib, tree)]
    for i in range(4):
        stale = list(identities); stale[i] += 1
        bad.append(call(lib, expectation, chance, cvar, tree, identities=tuple(stale)))
    mixed_chance = rc.Cert.from_buffer_copy(bytes(chance)); mixed_chance.ambiguity += 1
    bad.append(call(lib, expectation, mixed_chance, cvar, tree))
    mixed_cvar = rv.Cert.from_buffer_copy(bytes(cvar)); mixed_cvar.common_den += 1
    bad.append(call(lib, expectation, chance, mixed_cvar, tree))
    mixed_expectation = re.Cert.from_buffer_copy(bytes(expectation)); mixed_expectation.tree += 1
    bad.append(call(lib, mixed_expectation, chance, cvar, tree))
    abstaining = re.a.m.t.fixture(lib, True)[0]
    bad.append(call(lib, expectation, chance, cvar, abstaining))
    rejection = all(rejected_atomically(result) for result in bad)

    metadata = json.loads((R / "build-round435/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round435"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "all_physical_and_robust_fields_derived_exactly": derived,
        "exact_chance_numerators_preserved_without_float": exact_chance,
        "deterministic_content_receipt": deterministic,
        "mixed_chain_confidence_denominator_stale_semantics_abstaining_rejected_atomically": rejection,
        "comparison_ranking_policy_runtime_hardware_safety_selection_execution_denied": authority,
        "package_metadata_abi99": metadata.get("robust_candidate_risk_context_abi_version") == 99,
        "native_suite_102_of_102": suite.returncode == 0 and count == 102,
    }
    report = {
        "round": 435, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "candidate_id": good[1].candidate if good[0] == 0 else None,
        "probability_denominator": good[1].common_den if good[0] == 0 else None,
        "comparison_authorized": False, "execution_authorized": False,
        "native_tests": f"{count}/102", "project_complete": False,
    }
    (R / "data/round-435-robust-candidate-risk-context.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
