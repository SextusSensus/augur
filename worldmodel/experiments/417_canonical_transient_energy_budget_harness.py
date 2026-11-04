"""Focused ABI81 canonical ABI61-over-ABI80 verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round417/Release/worldmodel_action_filter.dll"
N = 32


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


h = load("r397_for_417", "397_transient_energy_budget_harness.py")


class Portable(C.Structure):
    _fields_ = [
        ("size", C.c_uint32), ("abi", C.c_uint32),
        *[(name, C.c_uint32) for name in (
            "accepted", "status", "valid", "abstained", "dimension", "unit",
            "bus_count", "thermal_count", "kind", "logical", "canonical", "reserved")],
        *[(name, C.c_uint64) for name in (
            "evidence", "set_id", "provenance", "budget_sample", "embodiment",
            "state", "candidate", "space", "child")],
        ("channels", C.c_uint64 * N), ("buses", C.c_uint64 * N),
        ("thermals", C.c_uint64 * N),
        *[(name, C.c_double * N) for name in (
            "conversion", "resistance", "voltage", "current", "electrical", "heat")],
        ("bus_resources", C.c_uint64 * N), ("thermal_resources", C.c_uint64 * N),
        *[(name, C.c_double * N) for name in (
            "bus_total", "bus_remaining", "thermal_total", "thermal_remaining")],
    ]


def native(lib, members, buses, thermals, valid=True):
    ar, ai, ac, keep = h.upstream(lib, valid)
    result = h.call(lib.wm_validate_transient_energy_budget, ar, ai, ac,
                    members, buses, thermals)
    assert result[0] == 0
    return result[1], ac, (ar, ai, keep, result)


def canonical(lib, certificate, child):
    size_fn = lib.wm_canonical_transient_energy_budget_size
    encode = lib.wm_encode_canonical_transient_energy_budget
    decode = lib.wm_decode_canonical_transient_energy_budget
    resolve = lib.wm_resolve_canonical_transient_energy_budget
    size_fn.restype = encode.restype = decode.restype = resolve.restype = C.c_uint32
    size = C.c_size_t()
    assert size_fn(C.byref(certificate), C.byref(size)) == 0
    wire = (C.c_ubyte * size.value)()
    written = C.c_size_t()
    assert encode(C.byref(certificate), wire, size.value, C.byref(written)) == 0
    portable = Portable()
    assert decode(wire, size.value, C.byref(portable)) == 0
    replay = h.Cert()
    assert resolve(C.byref(portable), C.byref(child), C.byref(replay)) == 0
    return bytes(wire), portable, replay


def main():
    lib = C.CDLL(str(DLL))
    fn = lib.wm_validate_transient_energy_budget
    fn.restype = C.c_uint32
    members = [h.member(100), h.member(101)]
    bus = [h.budget(300, 100)]
    thermal = [h.budget(400, 100)]
    good = native(lib, members, bus, thermal)
    permuted = native(lib, list(reversed(members)), bus, thermal)
    bus_excess = native(lib, members, [h.budget(300, 10)], thermal)
    thermal_excess = native(lib, members, bus, [h.budget(400, 1)])
    abstained = native(lib, [], [], [], False)
    cases = [good, permuted, bus_excess, thermal_excess, abstained]
    encoded = [(case, canonical(lib, case[0], case[1])) for case in cases]

    replay = all(bytes(case[0]) == bytes(result[2]) for case, result in encoded)
    membership_order = encoded[0][1][0] == encoded[1][1][0]
    states = (encoded[0][1][1].valid == encoded[1][1][1].valid == 1 and
              all(encoded[k][1][1].abstained == 1 for k in (2, 3, 4)))
    witnesses = (good[0].conversion[0] == 1 and good[0].resistance[0] == 1 and
                 good[0].voltage[0] == 10 and good[0].bus_resources[0] == 300 and
                 good[0].thermal_resources[0] == 400)
    lengths = [len(result[0]) for _, result in encoded] == [328, 328, 328, 328, 136]

    # Resource input order is irrelevant, while the emitted resource tables are sorted.
    split_members = [h.member(100, 301, 401), h.member(101, 300, 400)]
    split_a = native(lib, split_members, [h.budget(301, 100), h.budget(300, 100)],
                     [h.budget(401, 100), h.budget(400, 100)])
    split_b = native(lib, split_members, [h.budget(300, 100), h.budget(301, 100)],
                     [h.budget(400, 100), h.budget(401, 100)])
    split_ca = canonical(lib, split_a[0], split_a[1])
    split_cb = canonical(lib, split_b[0], split_b[1])
    resource_order = (split_ca[0] == split_cb[0] and
                      list(split_ca[1].bus_resources[:2]) == [300, 301] and
                      list(split_ca[1].thermal_resources[:2]) == [400, 401])

    digest_fn = lib.wm_digest_canonical_continuous_actuator_derating
    digest_fn.restype = C.c_uint32
    child_digest = C.c_uint64()
    assert digest_fn(C.byref(good[1]), C.byref(child_digest)) == 0
    p = encoded[0][1][1]
    bound = (p.child == child_digest.value and
             (p.kind, p.logical, p.canonical) == (11, 60, 80))

    decode = lib.wm_decode_canonical_transient_energy_budget
    resolve = lib.wm_resolve_canonical_transient_energy_budget
    wire = encoded[0][1][0]
    malformed = []
    for bad in (wire[:-1], wire + b"\0", b"BAD!" + wire[4:],
                wire[:4] + (2).to_bytes(4, "little") + wire[8:]):
        raw = (C.c_ubyte * len(bad)).from_buffer_copy(bad)
        out = Portable()
        C.memset(C.byref(out), 0xA5, C.sizeof(out))
        before = bytes(out)
        malformed.append(decode(raw, len(bad), C.byref(out)) != 0 and bytes(out) == before)

    # Tuple zero starts at 136; derived current/electrical/heat are at 184/192/200.
    tamper = []
    for offset in (184, 192, 200):
        bad = bytearray(wire)
        bad[offset] ^= 1
        raw = (C.c_ubyte * len(bad)).from_buffer_copy(bad)
        portable = Portable()
        decoded = decode(raw, len(bad), C.byref(portable)) == 0
        out = h.Cert()
        C.memset(C.byref(out), 0xA5, C.sizeof(out))
        before = bytes(out)
        rejected = (not decoded or
                    (resolve(C.byref(portable), C.byref(good[1]), C.byref(out)) != 0 and
                     bytes(out) == before))
        tamper.append(rejected)

    wrong = Portable.from_buffer_copy(bytes(p))
    wrong.child += 1
    out = h.Cert()
    C.memset(C.byref(out), 0xA5, C.sizeof(out))
    before = bytes(out)
    wrong_child = (resolve(C.byref(wrong), C.byref(good[1]), C.byref(out)) != 0 and
                   bytes(out) == before)
    small = (C.c_ubyte * 327)()
    written = C.c_size_t(999)
    capacity = (lib.wm_encode_canonical_transient_energy_budget(
        C.byref(good[0]), small, 327, C.byref(written)) != 0 and written.value == 999)

    metadata = json.loads((R / "build-round417/worldmodel-action-filter-metadata.json").read_text())
    suite_run = subprocess.run(["ctest", "--test-dir", str(R / "build-round417"),
                                "-C", "Release", "--output-on-failure"],
                               capture_output=True, text=True)
    suite_count = suite_run.stdout.count("   Passed")
    gates = {
        "nominal_permuted_excess_abstention_replay": replay,
        "membership_order_independent_identity": membership_order,
        "resource_order_independent_sorted_identity": resource_order,
        "energy_feasibility_state_machine": states,
        "complete_energy_and_resource_witnesses_retained": witnesses,
        "variable_canonical_lengths": lengths,
        "canonical_abi80_child_digest_bound": bound,
        "derived_physics_tamper_rejected": all(tamper),
        "malformed_wrong_child_capacity_atomic": all(malformed) and wrong_child and capacity,
        "package_metadata_abi81": metadata.get("canonical_transient_energy_budget_abi_version") == 81,
        "native_suite_84_of_84": suite_run.returncode == 0 and suite_count == 84,
    }
    report = {
        "round": 417,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "parent_bytes": {"two_actuator_one_bus_one_thermal": 328, "abstained": 136},
        "two_actuator_child_graph_bytes": 2756,
        "portable_through_logical_abi": 61,
        "native_tests": f"{suite_count}/84",
        "full_abi66_portability_complete": False,
        "project_complete": False,
    }
    (R / "data/round-417-canonical-transient-energy-budget.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if suite_run.returncode != 0:
        print(suite_run.stdout)
        print(suite_run.stderr)
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
