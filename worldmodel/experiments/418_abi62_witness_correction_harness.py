"""Verify corrected ABI62 retains complete controller recurrence witnesses."""
import ctypes as C, importlib.util, json, pathlib, subprocess

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round417/Release/worldmodel_action_filter.dll"
N = 32


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


h = load("r398_for_418", "398_closed_loop_error_tube_harness.py")


class CorrectedCert(C.Structure):
    _fields_ = [
        ("size", C.c_uint32), ("abi", C.c_uint32),
        *[(x, C.c_uint32) for x in
          ("accepted", "status", "valid", "abstained", "dimension", "revision", "steps", "r0")],
        *[(x, C.c_uint64) for x in
          ("evidence", "model", "provenance", "controller_sample", "embodiment", "state", "candidate", "space")],
        ("dt", C.c_double), ("rho", C.c_double), ("channels", C.c_uint64 * N),
        ("lower", (C.c_double * N) * N), ("upper", (C.c_double * N) * N),
        *[(x, C.c_double * N) for x in
          ("p0", "pw", "v0", "vw", "f0", "fw", "pmax", "vmax", "fmax", "pmargin", "vmargin", "fmargin")],
        ("energy", h.h.Cert),
    ]


def upstream(lib, valid=True):
    er, ei, ec, keep = h.upstream(lib, valid)
    return er, ei, ec, keep


def call(lib, er, ei, ec, axes, steps=5):
    array = (h.Axis * len(axes))(*axes)
    request = h.Req(C.sizeof(h.Req), 62, 1, 1, 398, 1501, 1502, 1503,
                    ec.embodiment, ec.state, steps, 0, .1, C.pointer(er))
    inputs = h.Inputs(C.sizeof(h.Inputs), 62, C.pointer(ei), C.pointer(ec),
                      array, len(axes), 0)
    output = CorrectedCert()
    summary = h.Summary()
    C.memset(C.byref(output), 0xA5, C.sizeof(output))
    C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
    rc = lib.wm_validate_closed_loop_error_tube(
        C.byref(request), C.byref(inputs), C.byref(output), C.byref(summary))
    return rc, output, summary, (array, request, inputs)


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_validate_closed_loop_error_tube.restype = C.c_uint32
    er, ei, ec, keep = upstream(lib)
    axes = [h.axis(100, (.2, .1)), h.axis(101, (.1, .2))]
    good = call(lib, er, ei, ec, axes)
    permuted = call(lib, er, ei, ec, list(reversed(axes)))
    changed_matrix = call(lib, er, ei, ec,
                          [h.axis(100, (.25, .1)), h.axis(101, (.1, .2))])
    changed_radius = call(lib, er, ei, ec,
                          [h.axis(100, (.2, .1), .02), axes[1]])
    xr, xi, xc, xkeep = upstream(lib, False)
    abstained = call(lib, xr, xi, xc, [])

    retained = (good[0] == 0 and good[1].valid == 1 and
                good[1].lower[0][0] == .2 and good[1].upper[0][1] == .1 and
                good[1].p0[0] == .01 and good[1].pw[0] == .001 and
                good[1].v0[0] == .01 and good[1].vw[0] == .001 and
                good[1].f0[0] == .01 and good[1].fw[0] == .001)
    order = bytes(good[1]) == bytes(permuted[1])
    sensitivity = (bytes(good[1]) != bytes(changed_matrix[1]) and
                   bytes(good[1]) != bytes(changed_radius[1]))
    inactive_zero = all(good[1].lower[a][b] == 0 and good[1].upper[a][b] == 0
                        for a in range(N) for b in range(N)
                        if a >= 2 or b >= 2)
    propagation = abstained[0] == 0 and abstained[1].abstained == 1
    authority = not any((good[2].runtime, good[2].hardware, good[2].execution))
    suite = subprocess.run(["ctest", "--test-dir", str(R / "build-round417"),
                            "-C", "Release", "--output-on-failure"],
                           capture_output=True, text=True)
    count = suite.stdout.count("   Passed")
    gates = {
        "complete_matrix_and_radius_witnesses_retained": retained,
        "axis_permutation_is_byte_identical": order,
        "matrix_and_radius_changes_change_receipt": sensitivity,
        "inactive_matrix_and_axis_storage_zero": inactive_zero,
        "upstream_abstention_propagates": propagation,
        "no_hardware_or_execution_authority": authority,
        "native_dependency_suite_84_of_84": suite.returncode == 0 and count == 84,
    }
    report = {
        "round": 418,
        "phase": "logical_abi62_witness_correction",
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "native_tests": f"{count}/84",
        "canonical_abi82_implemented": False,
        "project_complete": False,
    }
    (R / "data/round-418-abi62-witness-correction.json").write_text(
        json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
