"""Focused logical ABI95 rational probability-ambiguity verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round431/Release/worldmodel_action_filter.dll"
N = 32

def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

m = load("r424_for_431", "424_exact_scenario_measure_harness.py")

class Req(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in ("size", "abi", "proposal", "revision")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "ambiguity", "provenance", "measure_identity")]
    _fields_ += [("measure", C.POINTER(m.Cert))]

class Inputs(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in ("size", "abi", "leaf_count", "reserved")]
    _fields_ += [(x, C.c_uint64 * N) for x in
                 ("leaves", "lower_nums", "lower_dens", "upper_nums", "upper_dens")]

class Cert(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "accepted", "status", "valid", "revision", "leaf_count",
                 "point", "reserved0", "reserved1")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("evidence", "ambiguity", "provenance", "measure", "measure_identity",
                  "tree", "common_den", "lower_sum", "upper_sum")]
    _fields_ += [(x, C.c_uint64 * N) for x in
                 ("leaves", "lower_nums", "upper_nums", "parent_nums", "parent_dens")]

class Summary(C.Structure):
    _fields_ = [(x, C.c_uint32) for x in
                ("size", "abi", "status", "accepted", "valid", "proposal", "leaf_count",
                 "point", "runtime", "hardware", "execution", "ranking", "selection",
                 "policy", "safety")]
    _fields_ += [(x, C.c_uint64) for x in
                 ("ambiguity", "measure", "tree", "common_den")]

def identity(lib, value):
    lib.wm_certificate_content_id.restype = C.c_uint64
    return lib.wm_certificate_content_id(
        C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))

def parent(lib):
    tree = m.t.fixture(lib)[0]
    root = list(tree.nodes[0].transition_ids[:2])
    child = list(tree.nodes[1].transition_ids[:2])
    result = m.call(lib, tree, [(root[0], 8), (root[1], 12), (child[0], 5),
                                (child[1], 15)])
    assert result[0] == 0
    return result[1], result

def exact_bounds(measure):
    return [(measure.leaves[i], measure.leaf_nums[i], measure.leaf_dens[i],
             measure.leaf_nums[i], measure.leaf_dens[i])
            for i in range(measure.leaf_count)]

def call(lib, measure, bounds, mutate_request=None, mutate_inputs=None):
    request = Req(C.sizeof(Req), 95, 1, 1, 431, 9501, 9502, identity(lib, measure),
                  C.pointer(measure))
    inputs = Inputs()
    inputs.size, inputs.abi, inputs.leaf_count = C.sizeof(Inputs), 95, len(bounds)
    for i, row in enumerate(bounds[:N]):
        inputs.leaves[i], inputs.lower_nums[i], inputs.lower_dens[i], \
            inputs.upper_nums[i], inputs.upper_dens[i] = row
    if mutate_request:
        mutate_request(request)
    if mutate_inputs:
        mutate_inputs(inputs)
    certificate, summary = Cert(), Summary()
    C.memset(C.byref(certificate), 0xA5, C.sizeof(certificate))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    before = bytes(certificate), bytes(summary)
    rc = lib.wm_validate_probability_ambiguity_envelope(
        C.byref(request), C.byref(inputs), C.byref(certificate), C.byref(summary))
    return rc, certificate, summary, before

def rejected_atomically(result):
    return result[0] != 0 and bytes(result[1]) == result[3][0] and bytes(result[2]) == result[3][1]

def main():
    lib = C.CDLL(str(DLL))
    lib.wm_validate_probability_ambiguity_envelope.restype = C.c_uint32
    measure, keep = parent(lib)
    masses = {measure.leaves[i]: (measure.leaf_nums[i], measure.leaf_dens[i])
              for i in range(measure.leaf_count)}
    proper = []
    for leaf, fraction in masses.items():
        if fraction == (1, 10): proper.append((leaf, 1, 20, 3, 20))
        elif fraction == (3, 10): proper.append((leaf, 1, 5, 2, 5))
        elif fraction == (3, 5): proper.append((leaf, 1, 2, 7, 10))
        else: raise AssertionError(f"unexpected mass {fraction}")
    good = call(lib, measure, proper)
    proper_ok = (good[0] == 0 and good[1].valid and not good[1].point and
                 good[1].common_den == 20 and good[1].lower_sum == 15 and
                 good[1].upper_sum == 25)
    point = call(lib, measure, exact_bounds(measure))
    point_ok = point[0] == 0 and point[1].point == 1
    singleton_parent = m.Cert.from_buffer_copy(bytes(measure))
    singleton_parent.leaf_count = 1
    singleton_parent.leaf_nums[0], singleton_parent.leaf_dens[0] = 1, 1
    for i in range(1, N):
        singleton_parent.leaves[i] = singleton_parent.leaf_nums[i] = 0
        singleton_parent.leaf_dens[i] = singleton_parent.path_lengths[i] = 0
        singleton_parent.leaf_reserved[i] = 0
    singleton = call(lib, singleton_parent,
                     [(singleton_parent.leaves[0], 1, 1, 1, 1)])
    singleton_ok = singleton[0] == 0 and singleton[1].leaf_count == 1 and singleton[1].point
    boundary = [(measure.leaves[i], measure.leaf_nums[i], measure.leaf_dens[i], 1, 1)
                for i in range(measure.leaf_count)]
    boundary_result = call(lib, measure, boundary)
    boundary_ok = (boundary_result[0] == 0 and boundary_result[1].point == 1 and
                   boundary_result[1].lower_sum == boundary_result[1].common_den)
    permuted = call(lib, measure, list(reversed(proper)))
    permutation_ok = permuted[0] == 0 and bytes(permuted[1]) == bytes(good[1])
    containment_ok = all(
        good[1].lower_nums[i] * good[1].parent_dens[i] <=
        good[1].parent_nums[i] * good[1].common_den <=
        good[1].upper_nums[i] * good[1].parent_dens[i]
        for i in range(good[1].leaf_count))

    bad = []
    bad.append(call(lib, measure, proper[:-1]))
    duplicate = list(proper); duplicate[1] = duplicate[0]
    bad.append(call(lib, measure, duplicate))
    reversed_bound = list(proper); reversed_bound[0] = (reversed_bound[0][0], 3, 4, 1, 4)
    bad.append(call(lib, measure, reversed_bound))
    misses_parent = list(proper); misses_parent[0] = (misses_parent[0][0], 0, 1, 1, 20)
    bad.append(call(lib, measure, misses_parent))
    empty_simplex = [(row[0], 1, 2, 1, 1) for row in proper]
    bad.append(call(lib, measure, empty_simplex))
    bad.append(call(lib, measure, proper,
                    mutate_request=lambda request: setattr(request, "measure_identity",
                                                            request.measure_identity + 1)))
    def hidden_tail(inputs):
        inputs.lower_dens[inputs.leaf_count] = 1
    bad.append(call(lib, measure, proper, mutate_inputs=hidden_tail))
    overflow = list(proper)
    overflow[0] = (overflow[0][0], 0, 4294967291, 4294967279, 4294967279)
    bad.append(call(lib, measure, overflow))
    malformed = m.Cert.from_buffer_copy(bytes(measure)); malformed.leaf_nums[0] += 1
    bad.append(call(lib, malformed, proper))
    rejection_ok = all(rejected_atomically(result) for result in bad)
    deterministic = bytes(good[1]) == bytes(call(lib, measure, proper)[1])
    authority_ok = not any((good[2].runtime, good[2].hardware, good[2].execution,
                            good[2].ranking, good[2].selection, good[2].policy,
                            good[2].safety))

    metadata = json.loads((R / "build-round431/worldmodel-action-filter-metadata.json").read_text())
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round431"), "-C",
                            "Release", "--output-on-failure"], capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "singleton_proper_point_and_boundary_feasible_envelopes": singleton_ok and proper_ok and point_ok and boundary_ok,
        "leaf_order_permutation_invariant": permutation_ok,
        "exact_parent_measure_contained": containment_ok,
        "simplex_intersection_proved_by_exact_sums": good[1].lower_sum <= 20 <= good[1].upper_sum,
        "empty_simplex_missing_duplicate_reversed_stale_hidden_tail_overflow_malformed_rejected_atomically": rejection_ok,
        "deterministic_receipt": deterministic,
        "runtime_hardware_execution_ranking_selection_policy_safety_denied": authority_ok,
        "package_metadata_abi95": metadata.get("probability_ambiguity_envelope_abi_version") == 95,
        "native_suite_98_of_98": suite.returncode == 0 and count == 98,
    }
    report = {
        "round": 431, "result": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
        "leaf_count": measure.leaf_count, "ambiguity_common_denominator": 20,
        "empirical_coverage_established": False, "execution_authorized": False,
        "native_tests": f"{count}/98", "project_complete": False,
    }
    (R / "data/round-431-probability-ambiguity-envelope.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite.returncode: print(suite.stdout)
    return 0 if report["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
