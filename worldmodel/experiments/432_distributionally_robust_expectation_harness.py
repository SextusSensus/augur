"""Focused logical ABI96 distributionally robust expectation verifier."""
import ctypes as C
import decimal
import importlib.util
import itertools
import json
import math
import pathlib
import random
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round432/Release/worldmodel_action_filter.dll"
Q, N = 6, 32

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

a = load("r431_for_432", "431_probability_ambiguity_envelope_harness.py")
o = load("r425_for_432", "425_dimensioned_leaf_outcome_harness.py")
e = load("r426_for_432", "426_exact_expected_cost_harness.py")

class Req(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in ("size", "abi", "proposal", "revision")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "robust", "provenance", "ambiguity_identity",
                  "outcome_identity")]
    _fields_ += [("ambiguity", C.POINTER(a.Cert)), ("outcomes", C.POINTER(o.Cert))]

class Cert(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "accepted", "status", "valid", "revision", "leaf_count",
                 "quantity_count", "reserved0", "reserved1")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "robust", "provenance", "ambiguity", "ambiguity_identity",
                  "outcome", "outcome_identity", "measure", "measure_identity", "tree",
                  "common_den")]
    _fields_ += [("kinds", C.c_uint32 * Q), ("directions", C.c_uint32 * Q),
                 ("quantity_ids", C.c_uint64 * Q), ("dims", (C.c_int8 * 7) * Q),
                 ("reserved", C.c_uint8 * Q), ("lowers", C.c_double * Q),
                 ("uppers", C.c_double * Q),
                 ("min_masses", (C.c_uint64 * N) * Q),
                 ("max_masses", (C.c_uint64 * N) * Q)]

class Summary(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "status", "accepted", "valid", "proposal", "leaf_count",
                 "quantity_count", "runtime", "hardware", "execution", "ranking",
                 "selection", "cvar", "policy", "safety")]
    _fields_ += [(x, C.c_uint64) for x in ("robust", "ambiguity", "outcome", "tree")]

def identity(lib, value):
    return a.identity(lib, value)

def call(lib, ambiguity, outcomes, ai=None, oi=None):
    request = Req(C.sizeof(Req), 96, 1, 1, 432, 9601, 9602,
                  identity(lib, ambiguity) if ai is None else ai,
                  identity(lib, outcomes) if oi is None else oi,
                  C.pointer(ambiguity), C.pointer(outcomes))
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc = lib.wm_compute_distributionally_robust_expectation(
        C.byref(request), C.byref(certificate), C.byref(summary))
    return rc, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def outcome_row(outcomes, leaf, kind):
    return next(i for i in range(outcomes.row_count)
                if outcomes.leaves[i] == leaf and outcomes.kinds[i] == kind)

def oracle(ambiguity, outcomes, kind, upper):
    decimal.getcontext().prec = 100
    feasible = []
    ranges = [range(ambiguity.lower_nums[i], ambiguity.upper_nums[i] + 1)
              for i in range(ambiguity.leaf_count)]
    for masses in itertools.product(*ranges):
        if sum(masses) == ambiguity.common_den:
            total = decimal.Decimal(0)
            for i, mass in enumerate(masses):
                row = outcome_row(outcomes, ambiguity.leaves[i], kind)
                cost = outcomes.cost_uppers[row] if upper else outcomes.cost_lowers[row]
                total += decimal.Decimal(mass) * decimal.Decimal.from_float(cost) / \
                         decimal.Decimal(ambiguity.common_den)
            feasible.append((total, masses))
    return (max if upper else min)(feasible, key=lambda item: (item[0], item[1]))

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_compute_distributionally_robust_expectation.restype = C.c_uint32
    measure, measure_keep = a.parent(lib)
    outcome_measure = o.p.Cert.from_buffer_copy(bytes(measure))
    rows = o.rows(outcome_measure)
    outcome_result = o.call(lib, outcome_measure, rows)
    assert outcome_result[0] == 0
    outcomes = outcome_result[1]
    masses = {measure.leaves[i]: (measure.leaf_nums[i], measure.leaf_dens[i])
              for i in range(measure.leaf_count)}
    proper = []
    for leaf, fraction in masses.items():
        proper.append((leaf, 1, 20, 3, 20) if fraction == (1, 10) else
                      (leaf, 1, 5, 2, 5) if fraction == (3, 10) else
                      (leaf, 1, 2, 7, 10))
    ambiguity_result = a.call(lib, measure, proper)
    point_result = a.call(lib, measure, a.exact_bounds(measure))
    assert ambiguity_result[0] == point_result[0] == 0
    ambiguity, point = ambiguity_result[1], point_result[1]
    robust = call(lib, ambiguity, outcomes)
    point_robust = call(lib, point, outcomes)
    accepted = robust[0] == point_robust[0] == 0 and robust[1].quantity_count == 6

    oracle_ok = True
    witness_ok = True
    for q in range(Q):
        lower_ref, lower_mass = oracle(ambiguity, outcomes, q + 1, False)
        upper_ref, upper_mass = oracle(ambiguity, outcomes, q + 1, True)
        oracle_ok &= (decimal.Decimal.from_float(robust[1].lowers[q]) <= lower_ref <=
                      upper_ref <= decimal.Decimal.from_float(robust[1].uppers[q]))
        witness_ok &= (tuple(robust[1].min_masses[q][:ambiguity.leaf_count]) == lower_mass and
                       tuple(robust[1].max_masses[q][:ambiguity.leaf_count]) == upper_mass and
                       sum(robust[1].min_masses[q][:ambiguity.leaf_count]) == ambiguity.common_den and
                       sum(robust[1].max_masses[q][:ambiguity.leaf_count]) == ambiguity.common_den)

    exact_measure = e.o.p.Cert.from_buffer_copy(bytes(measure))
    exact_outcomes = e.o.Cert.from_buffer_copy(bytes(outcomes))
    exact = e.call(lib, exact_measure, exact_outcomes)
    point_equality = exact[0] == 0 and all(
        point_robust[1].lowers[q] <= exact[1].expected_lowers[q] <=
        exact[1].expected_uppers[q] <= point_robust[1].uppers[q]
        for q in range(Q))
    monotonicity = all(robust[1].lowers[q] <= point_robust[1].lowers[q] and
                       robust[1].uppers[q] >= point_robust[1].uppers[q] for q in range(Q))

    shuffled_rows = list(rows); random.Random(432).shuffle(shuffled_rows)
    shuffled_outcome = o.call(lib, outcome_measure, shuffled_rows)[1]
    permuted_ambiguity = a.call(lib, measure, list(reversed(proper)))[1]
    permuted = call(lib, permuted_ambiguity, shuffled_outcome)
    permutation_ok = permuted[0] == 0 and bytes(permuted[1]) == bytes(robust[1])

    bad = [call(lib, ambiguity, outcomes, identity(lib, ambiguity) + 1),
           call(lib, ambiguity, outcomes, None, identity(lib, outcomes) + 1)]
    variants = []
    missing = o.Cert.from_buffer_copy(bytes(outcomes)); missing.row_count -= 1; variants.append(missing)
    dimension = o.Cert.from_buffer_copy(bytes(outcomes)); dimension.dims[0][0] += 1; variants.append(dimension)
    direction = o.Cert.from_buffer_copy(bytes(outcomes)); direction.directions[0] = 0; variants.append(direction)
    nonfinite = o.Cert.from_buffer_copy(bytes(outcomes)); nonfinite.cost_lowers[0] = math.nan; variants.append(nonfinite)
    mismatch = o.Cert.from_buffer_copy(bytes(outcomes)); mismatch.measure += 1; variants.append(mismatch)
    for variant in variants:
        bad.append(call(lib, ambiguity, variant, identity(lib, ambiguity), identity(lib, variant)))
    malformed = a.Cert.from_buffer_copy(bytes(ambiguity)); malformed.lower_sum = malformed.common_den + 1
    bad.append(call(lib, malformed, outcomes, identity(lib, malformed), identity(lib, outcomes)))
    rejection_ok = all(rejected_atomically(result) for result in bad)
    deterministic = bytes(robust[1]) == bytes(call(lib, ambiguity, outcomes)[1])
    authority_ok = not any((robust[2].runtime, robust[2].hardware, robust[2].execution,
                            robust[2].ranking, robust[2].selection, robust[2].cvar,
                            robust[2].policy, robust[2].safety))

    metadata = json.loads((R / "build-round432/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round432"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "point_envelope_contains_abi90_expectation": accepted and point_equality,
        "all_six_quantities_match_exhaustive_integer_mass_oracle": oracle_ok,
        "exact_extremizing_mass_witnesses": witness_ok,
        "leaf_input_permutation_invariant": permutation_ok,
        "ambiguity_widening_cannot_tighten_interval": monotonicity,
        "stale_mismatched_missing_dimensional_nonfinite_malformed_rejected_atomically": rejection_ok,
        "deterministic_receipt": deterministic,
        "runtime_hardware_execution_ranking_selection_cvar_policy_safety_denied": authority_ok,
        "package_metadata_abi96": metadata.get("distributionally_robust_expectation_abi_version") == 96,
        "native_suite_99_of_99": suite.returncode == 0 and count == 99,
    }
    report = {
        "round": 432, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "quantity_count": Q, "leaf_count": ambiguity.leaf_count,
        "probability_denominator": ambiguity.common_den, "empirical_coverage_established": False,
        "execution_authorized": False, "native_tests": f"{count}/99", "project_complete": False,
    }
    (R / "data/round-432-distributionally-robust-expectation.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
