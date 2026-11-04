"""Focused logical ABI98 distributionally robust terminal-loss CVaR verifier."""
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
DLL = R / "build-round434/Release/worldmodel_action_filter.dll"
N = 32

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

x = load("r432_for_434", "432_distributionally_robust_expectation_harness.py")
r91 = load("r427_for_434", "427_exact_cvar_terminal_loss_harness.py")

class Req(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in ("size", "abi", "proposal", "revision")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "cvar", "provenance", "alpha_num", "alpha_den",
                  "ambiguity_identity", "outcome_identity")]
    _fields_ += [("ambiguity", C.POINTER(x.a.Cert)), ("outcomes", C.POINTER(x.o.Cert))]

class Cert(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "accepted", "status", "valid", "revision", "leaf_count",
                 "kind", "reserved0", "reserved1")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("evidence", "cvar", "provenance", "alpha_num", "alpha_den",
                  "ambiguity", "ambiguity_identity", "outcome", "outcome_identity",
                  "measure", "measure_identity", "tree", "common_den",
                  "lower_threshold_leaf", "upper_threshold_leaf")]
    _fields_ += [(z, C.c_double) for z in
                 ("lower_threshold", "upper_threshold", "cvar_lower", "cvar_upper")]
    _fields_ += [("min_masses", C.c_uint64 * N), ("max_masses", C.c_uint64 * N)]

class Summary(C.Structure):
    _fields_ = [(z, C.c_uint32) for z in
                ("size", "abi", "status", "accepted", "valid", "proposal", "leaf_count",
                 "runtime", "hardware", "execution", "ranking", "selection", "policy",
                 "safety")]
    _fields_ += [(z, C.c_uint64) for z in
                 ("cvar", "ambiguity", "outcome", "tree", "alpha_num", "alpha_den")]

def identity(lib, value): return x.identity(lib, value)

def call(lib, ambiguity, outcomes, alpha=(3, 5), ai=None, oi=None):
    request = Req(C.sizeof(Req), 98, 1, 1, 434, 9801, 9802, alpha[0], alpha[1],
                  identity(lib, ambiguity) if ai is None else ai,
                  identity(lib, outcomes) if oi is None else oi,
                  C.pointer(ambiguity), C.pointer(outcomes))
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc = lib.wm_compute_distributionally_robust_cvar(
        C.byref(request), C.byref(certificate), C.byref(summary))
    return rc, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def feasible(ambiguity):
    ranges = [range(ambiguity.lower_nums[i], ambiguity.upper_nums[i] + 1)
              for i in range(ambiguity.leaf_count)]
    return [m for m in itertools.product(*ranges) if sum(m) == ambiguity.common_den]

def losses(outcomes, ambiguity, upper):
    return [outcomes.cost_uppers[x.outcome_row(outcomes, ambiguity.leaves[i], 6)] if upper
            else outcomes.cost_lowers[x.outcome_row(outcomes, ambiguity.leaves[i], 6)]
            for i in range(ambiguity.leaf_count)]

def cvar_reference(masses, denominator, values, alpha):
    decimal.getcontext().prec = 100
    aa = decimal.Decimal(alpha[0]) / decimal.Decimal(alpha[1])
    candidates = []
    for eta_float in values:
        eta = decimal.Decimal.from_float(eta_float)
        excess = sum(decimal.Decimal(masses[i]) / decimal.Decimal(denominator) *
                     max(decimal.Decimal(0), decimal.Decimal.from_float(values[i]) - eta)
                     for i in range(len(values)))
        candidates.append((eta + excess / (decimal.Decimal(1) - aa), eta_float))
    return min(candidates)

def oracle(ambiguity, outcomes, alpha, upper):
    values = losses(outcomes, ambiguity, upper)
    rows = [(cvar_reference(mass, ambiguity.common_den, values, alpha)[0], mass)
            for mass in feasible(ambiguity)]
    return (max if upper else min)(rows, key=lambda item: item[0])

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_compute_distributionally_robust_cvar.restype = C.c_uint32
    measure, measure_keep = x.a.parent(lib)
    outcome_measure = x.o.p.Cert.from_buffer_copy(bytes(measure))
    rows = x.o.rows(outcome_measure)
    leaves = sorted(measure.leaves[:measure.leaf_count])
    loss_intervals = [(0.2, 0.3), (0.6, 0.7), (0.9, 1.0)]
    for row in rows:
        if row.kind == 6:
            row.direction = 1
            row.lower, row.upper = loss_intervals[leaves.index(row.leaf)]
            row.limit = 2.0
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

    alphas = [(1, 2), (3, 5), (4, 5)]
    oracle_ok = witness_ok = point_ok = monotonicity = True
    representative = None
    for alpha in alphas:
        robust = call(lib, ambiguity, outcomes, alpha)
        point_robust = call(lib, point, outcomes, alpha)
        representative = representative or robust
        lower_ref, _ = oracle(ambiguity, outcomes, alpha, False)
        upper_ref, _ = oracle(ambiguity, outcomes, alpha, True)
        oracle_ok &= (robust[0] == 0 and
                      decimal.Decimal.from_float(robust[1].cvar_lower) <= lower_ref <=
                      upper_ref <= decimal.Decimal.from_float(robust[1].cvar_upper))
        min_mass = tuple(robust[1].min_masses[:ambiguity.leaf_count])
        max_mass = tuple(robust[1].max_masses[:ambiguity.leaf_count])
        witness_ok &= (min_mass in feasible(ambiguity) and max_mass in feasible(ambiguity) and
                       cvar_reference(min_mass, ambiguity.common_den,
                                      losses(outcomes, ambiguity, False), alpha)[0] == lower_ref and
                       cvar_reference(max_mass, ambiguity.common_den,
                                      losses(outcomes, ambiguity, True), alpha)[0] == upper_ref and
                       robust[1].lower_threshold in losses(outcomes, ambiguity, False) and
                       robust[1].upper_threshold in losses(outcomes, ambiguity, True))
        monotonicity &= (robust[1].cvar_lower <= point_robust[1].cvar_lower and
                         robust[1].cvar_upper >= point_robust[1].cvar_upper)
        exact_measure = r91.o.p.Cert.from_buffer_copy(bytes(measure))
        exact_outcomes = r91.o.Cert.from_buffer_copy(bytes(outcomes))
        aggregation_measure = r91.e.o.p.Cert.from_buffer_copy(bytes(measure))
        aggregation_outcomes = r91.e.o.Cert.from_buffer_copy(bytes(outcomes))
        exact_aggregation = r91.e.call(lib, aggregation_measure, aggregation_outcomes)[1]
        exact_risk = r91.call(lib, exact_measure, exact_outcomes, exact_aggregation,
                              alpha[0], alpha[1])
        point_ok &= (exact_risk[0] == 0 and
                     point_robust[1].cvar_lower <= exact_risk[1].cvar_lower and
                     point_robust[1].cvar_upper >= exact_risk[1].cvar_upper)

    tied_rows = [x.o.Row.from_buffer_copy(bytes(row)) for row in rows]
    for row in tied_rows:
        if row.kind == 6 and row.leaf in leaves[1:]: row.lower, row.upper = 0.6, 0.7
    tied = x.o.call(lib, outcome_measure, tied_rows)[1]
    tie_a, tie_b = call(lib, ambiguity, tied), call(lib, ambiguity, tied)
    ties_ok = tie_a[0] == 0 and bytes(tie_a[1]) == bytes(tie_b[1])
    shuffled = list(tied_rows); random.Random(434).shuffle(shuffled)
    permuted_outcomes = x.o.call(lib, outcome_measure, shuffled)[1]
    permuted_ambiguity = x.a.call(lib, measure, list(reversed(proper)))[1]
    permutation_ok = bytes(call(lib, permuted_ambiguity, permuted_outcomes)[1]) == bytes(tie_a[1])

    bad = [call(lib, ambiguity, outcomes, (0, 1)), call(lib, ambiguity, outcomes, (1, 1)),
           call(lib, ambiguity, outcomes, (2, 1)),
           call(lib, ambiguity, outcomes, ai=identity(lib, ambiguity) + 1),
           call(lib, ambiguity, outcomes, oi=identity(lib, outcomes) + 1)]
    variants = []
    dim = x.o.Cert.from_buffer_copy(bytes(outcomes)); dim.dims[5][0] = 1; variants.append(dim)
    direction = x.o.Cert.from_buffer_copy(bytes(outcomes)); direction.directions[5] = 2; variants.append(direction)
    nonfinite = x.o.Cert.from_buffer_copy(bytes(outcomes)); nonfinite.cost_lowers[5] = math.nan; variants.append(nonfinite)
    reversed_cost = x.o.Cert.from_buffer_copy(bytes(outcomes)); reversed_cost.cost_lowers[5] = 2; variants.append(reversed_cost)
    mismatch = x.o.Cert.from_buffer_copy(bytes(outcomes)); mismatch.measure += 1; variants.append(mismatch)
    for variant in variants:
        bad.append(call(lib, ambiguity, variant, ai=identity(lib, ambiguity), oi=identity(lib, variant)))
    malformed = x.a.Cert.from_buffer_copy(bytes(ambiguity)); malformed.lower_sum = malformed.common_den + 1
    bad.append(call(lib, malformed, outcomes, ai=identity(lib, malformed), oi=identity(lib, outcomes)))
    rejection_ok = all(rejected_atomically(result) for result in bad)
    deterministic = bytes(representative[1]) == bytes(call(lib, ambiguity, outcomes, alphas[0])[1])
    authority_ok = not any((representative[2].runtime, representative[2].hardware,
                            representative[2].execution, representative[2].ranking,
                            representative[2].selection, representative[2].policy,
                            representative[2].safety))

    metadata = json.loads((R / "build-round434/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round434"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "point_envelope_contains_abi91_multiple_confidences": point_ok,
        "proper_envelope_matches_exhaustive_mass_cvar_oracle": oracle_ok,
        "extremizing_mass_and_threshold_witnesses": witness_ok,
        "ambiguity_widening_cannot_tighten_cvar": monotonicity,
        "equal_loss_ties_and_leaf_permutation_deterministic": ties_ok and permutation_ok,
        "invalid_alpha_stale_mismatch_dimension_direction_nonfinite_malformed_rejected_atomically": rejection_ok,
        "deterministic_receipt": deterministic,
        "runtime_hardware_execution_ranking_selection_policy_safety_denied": authority_ok,
        "package_metadata_abi98": metadata.get("distributionally_robust_cvar_abi_version") == 98,
        "native_suite_101_of_101": suite.returncode == 0 and count == 101,
    }
    report = {
        "round": 434, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "confidence_levels": [f"{a}/{b}" for a, b in alphas],
        "probability_denominator": ambiguity.common_den, "empirical_coverage_established": False,
        "execution_authorized": False, "native_tests": f"{count}/101", "project_complete": False,
    }
    (R / "data/round-434-distributionally-robust-cvar.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
