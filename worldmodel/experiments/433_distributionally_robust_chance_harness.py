"""Focused logical ABI97 distributionally robust chance verifier."""
import ctypes as C
import importlib.util
import itertools
import json
import pathlib
import random
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round433/Release/worldmodel_action_filter.dll"
Q, N = 6, 32

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

x = load("r432_for_433", "432_distributionally_robust_expectation_harness.py")

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in ("size", "abi", "proposal", "revision")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "chance", "provenance", "ambiguity_identity",
                  "outcome_identity")]
    _fields_ += [("ambiguity", C.POINTER(x.a.Cert)), ("outcomes", C.POINTER(x.o.Cert))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "valid", "revision", "leaf_count",
                 "quantity_count", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "chance", "provenance", "ambiguity", "ambiguity_identity",
                  "outcome", "outcome_identity", "measure", "measure_identity", "tree",
                  "common_den")]
    _fields_ += [("kinds", C.c_uint32 * Q), ("quantity_ids", C.c_uint64 * Q)]
    _fields_ += [(z, C.c_uint64 * Q) for z in
                 ("certain_lower", "certain_upper", "possible_lower", "possible_upper")]
    _fields_ += [(z, (C.c_uint64 * N) * Q) for z in
                 ("certain_min_masses", "certain_max_masses", "possible_min_masses",
                  "possible_max_masses")]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "valid", "proposal", "leaf_count",
                 "quantity_count", "runtime", "hardware", "execution", "ranking",
                 "selection", "policy", "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("chance", "ambiguity", "outcome", "tree", "common_den")]

def identity(lib, value): return x.identity(lib, value)

def call(lib, ambiguity, outcomes, ai=None, oi=None):
    request = Req(C.sizeof(Req), 97, 1, 1, 433, 9701, 9702,
                  identity(lib, ambiguity) if ai is None else ai,
                  identity(lib, outcomes) if oi is None else oi,
                  C.pointer(ambiguity), C.pointer(outcomes))
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc = lib.wm_compute_distributionally_robust_chance(
        C.byref(request), C.byref(certificate), C.byref(summary))
    return rc, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def feasible_masses(ambiguity):
    ranges = [range(ambiguity.lower_nums[i], ambiguity.upper_nums[i] + 1)
              for i in range(ambiguity.leaf_count)]
    return [m for m in itertools.product(*ranges) if sum(m) == ambiguity.common_den]

def indicator(outcomes, ambiguity, kind, possible):
    result = []
    for i in range(ambiguity.leaf_count):
        row = x.outcome_row(outcomes, ambiguity.leaves[i], kind)
        result.append(outcomes.possible[row] if possible else outcomes.certain[row])
    return result

def objective(masses, flags): return sum(m * f for m, f in zip(masses, flags))

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_compute_distributionally_robust_chance.restype = C.c_uint32
    measure, measure_keep = x.a.parent(lib)
    outcome_measure = x.o.p.Cert.from_buffer_copy(bytes(measure))
    rows = x.o.rows(outcome_measure)
    outcome_result = x.o.call(lib, outcome_measure, rows)
    assert outcome_result[0] == 0
    outcomes = outcome_result[1]
    masses = {measure.leaves[i]: (measure.leaf_nums[i], measure.leaf_dens[i])
              for i in range(measure.leaf_count)}
    proper = [(leaf, 1, 20, 3, 20) if fraction == (1, 10) else
              (leaf, 1, 5, 2, 5) if fraction == (3, 10) else
              (leaf, 1, 2, 7, 10) for leaf, fraction in masses.items()]
    ambiguity = x.a.call(lib, measure, proper)[1]
    point = x.a.call(lib, measure, x.a.exact_bounds(measure))[1]
    robust, point_robust = call(lib, ambiguity, outcomes), call(lib, point, outcomes)
    accepted = robust[0] == point_robust[0] == 0 and robust[1].quantity_count == Q

    feasible = feasible_masses(ambiguity)
    oracle_ok = witness_ok = ordering_ok = True
    for q in range(Q):
        for possible, lower_field, upper_field, min_field, max_field in (
            (False, "certain_lower", "certain_upper", "certain_min_masses", "certain_max_masses"),
            (True, "possible_lower", "possible_upper", "possible_min_masses", "possible_max_masses")):
            flags = indicator(outcomes, ambiguity, q + 1, possible)
            values = [objective(mass, flags) for mass in feasible]
            lower, upper = min(values), max(values)
            oracle_ok &= (getattr(robust[1], lower_field)[q] == lower and
                          getattr(robust[1], upper_field)[q] == upper)
            for field, expected in ((min_field, lower), (max_field, upper)):
                witness = tuple(getattr(robust[1], field)[q][:ambiguity.leaf_count])
                witness_ok &= (witness in feasible and objective(witness, flags) == expected)
        ordering_ok &= (robust[1].certain_lower[q] <= robust[1].certain_upper[q] <=
                        robust[1].possible_upper[q] and
                        robust[1].certain_lower[q] <= robust[1].possible_lower[q] <=
                        robust[1].possible_upper[q])

    exact_measure = x.e.o.p.Cert.from_buffer_copy(bytes(measure))
    exact_outcomes = x.e.o.Cert.from_buffer_copy(bytes(outcomes))
    exact = x.e.call(lib, exact_measure, exact_outcomes)
    point_equality = exact[0] == 0 and all(
        point_robust[1].possible_lower[q] * exact[1].common_den ==
        exact[1].possible_nums[q] * point_robust[1].common_den and
        point_robust[1].possible_upper[q] == point_robust[1].possible_lower[q] and
        point_robust[1].certain_lower[q] * exact[1].common_den ==
        exact[1].certain_nums[q] * point_robust[1].common_den and
        point_robust[1].certain_upper[q] == point_robust[1].certain_lower[q]
        for q in range(Q))
    monotonicity = all(
        robust[1].certain_lower[q] / robust[1].common_den <=
        point_robust[1].certain_lower[q] / point_robust[1].common_den <=
        robust[1].certain_upper[q] / robust[1].common_den and
        robust[1].possible_lower[q] / robust[1].common_den <=
        point_robust[1].possible_lower[q] / point_robust[1].common_den <=
        robust[1].possible_upper[q] / robust[1].common_den for q in range(Q))

    shuffled = list(rows); random.Random(433).shuffle(shuffled)
    permuted_outcomes = x.o.call(lib, outcome_measure, shuffled)[1]
    permuted_ambiguity = x.a.call(lib, measure, list(reversed(proper)))[1]
    permuted = call(lib, permuted_ambiguity, permuted_outcomes)
    permutation_ok = permuted[0] == 0 and bytes(permuted[1]) == bytes(robust[1])

    bad = [call(lib, ambiguity, outcomes, identity(lib, ambiguity) + 1),
           call(lib, ambiguity, outcomes, None, identity(lib, outcomes) + 1)]
    variants = []
    nonbinary = x.o.Cert.from_buffer_copy(bytes(outcomes)); nonbinary.possible[0] = 2; variants.append(nonbinary)
    inconsistent = x.o.Cert.from_buffer_copy(bytes(outcomes)); inconsistent.certain[0] = 1; inconsistent.possible[0] = 0; variants.append(inconsistent)
    missing = x.o.Cert.from_buffer_copy(bytes(outcomes)); missing.row_count -= 1; variants.append(missing)
    mismatch = x.o.Cert.from_buffer_copy(bytes(outcomes)); mismatch.measure += 1; variants.append(mismatch)
    for variant in variants:
        bad.append(call(lib, ambiguity, variant, identity(lib, ambiguity), identity(lib, variant)))
    malformed = x.a.Cert.from_buffer_copy(bytes(ambiguity)); malformed.upper_sum = 0
    bad.append(call(lib, malformed, outcomes, identity(lib, malformed), identity(lib, outcomes)))
    rejection_ok = all(rejected_atomically(result) for result in bad)
    deterministic = bytes(robust[1]) == bytes(call(lib, ambiguity, outcomes)[1])
    authority_ok = not any((robust[2].runtime, robust[2].hardware, robust[2].execution,
                            robust[2].ranking, robust[2].selection, robust[2].policy,
                            robust[2].safety))

    metadata = json.loads((R / "build-round433/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round433"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "point_envelope_equals_abi90_exact_chance": accepted and point_equality,
        "all_bounds_match_exhaustive_integer_mass_oracle": oracle_ok,
        "all_extremizing_mass_witnesses_are_feasible_and_optimal": witness_ok,
        "certain_possible_bound_ordering": ordering_ok,
        "leaf_input_permutation_invariant": permutation_ok,
        "ambiguity_widening_monotonic": monotonicity,
        "stale_mismatch_nonbinary_inconsistent_missing_malformed_rejected_atomically": rejection_ok,
        "deterministic_receipt": deterministic,
        "runtime_hardware_execution_ranking_selection_policy_safety_denied": authority_ok,
        "package_metadata_abi97": metadata.get("distributionally_robust_chance_abi_version") == 97,
        "native_suite_100_of_100": suite.returncode == 0 and count == 100,
    }
    report = {
        "round": 433, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "quantity_count": Q, "probability_denominator": ambiguity.common_den,
        "empirical_coverage_established": False, "execution_authorized": False,
        "native_tests": f"{count}/100", "project_complete": False,
    }
    (R / "data/round-433-distributionally-robust-chance.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
