"""Round 536: join a real ABI186 conformance certificate to ABI199."""
import ctypes as C
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAX = 8


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


r522 = load("round522_for_536", "522_embodiment_adapter_conformance_harness.py")


class Coordinate(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "abi", "index", "kind", "entity_kind", "component_index",
        "unit", "reserved0")]
    _fields_ += [("entity_id", C.c_uint64), ("coordinate_id", C.c_uint64),
                 ("lower", C.c_double), ("upper", C.c_double)]


class Schema(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "abi", "proposal", "revision", "dimension", "numerical_mode",
        "layout", "reserved0")]
    _fields_ += [(name, C.c_uint64) for name in (
        "evidence", "schema_id", "provenance", "seal")]
    _fields_ += [("coordinates", Coordinate * MAX)]


class ProviderOutput(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "status", "action_dimension", "memory_dimension", "reserved0",
        "reserved1", "reserved2", "reserved3")]
    _fields_ += [("action", C.c_double * MAX), ("memory", C.c_double * MAX)]


INFERENCE_U32 = (
    "size", "abi", "accepted", "status", "complete", "abstained", "reason",
    "revision", "target", "tensor_valid", "schema_valid", "binding_valid",
    "exact_worker", "worker_launched", "request_sent", "response_received",
    "sequence_valid", "length_valid", "digest_valid", "canaries_valid",
    "dimensions_valid", "finite", "unused_zero", "worker_exited", "worker_reaped",
    "resources", "lock_closed_once", "proposal_only", "controller", "hardware",
    "execution", "provider_quality", "physical_correctness", "realtime", "safety",
    "deployment", "reserved0", "reserved1")
INFERENCE_U64 = (
    "evidence", "inference_id", "provenance", "session", "request", "sequence",
    "tensor_identity", "input_identity", "schema_identity", "binding_identity",
    "manifest_identity", "process_request_identity", "plugin_identity",
    "provider_identity", "bundle_identity", "process_identity", "result_identity",
    "provider_state_identity", "elapsed_ns", "peak_memory")


class Inference(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in INFERENCE_U32]
    _fields_ += [(name, C.c_uint64) for name in INFERENCE_U64]
    _fields_ += [("output", ProviderOutput), ("provider_sha256", C.c_ubyte * 32)]


class Axis(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "abi", "target_index", "kind", "unit", "reserved0", "reserved1",
        "reserved2")]
    _fields_ += [("channel_id", C.c_uint64)]


class Interface(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "abi", "proposal", "revision", "available", "target", "dimension",
        "reserved0")]
    _fields_ += [(name, C.c_uint64) for name in (
        "evidence", "interface_id", "provenance", "seal", "adapter_identity",
        "conformance_identity", "schema_identity", "target_schema_identity",
        "registered_schema_identity", "embodiment_id", "action_space_id")]
    _fields_ += [("axes", Axis * MAX)]


class Request(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "abi", "proposal", "revision", "reserved0", "reserved1", "reserved2",
        "reserved3")]
    _fields_ += [(name, C.c_uint64) for name in (
        "evidence", "materialization_id", "provenance", "expected_inference",
        "expected_schema", "expected_adapter", "expected_conformance",
        "expected_interface")]
    _fields_ += [("inference", C.POINTER(Inference)), ("schema", C.POINTER(Schema)),
                 ("adapter", C.POINTER(r522.Manifest)),
                 ("conformance", C.POINTER(r522.Cert)),
                 ("interface", C.POINTER(Interface))]


CERT_U32 = (
    "size", "abi", "accepted", "status", "materialized", "abstained", "reason",
    "revision", "target", "dimension", "adapter_conformant", "mapping_bijective",
    "finite", "bounds", "proposal_only", "runtime", "controller", "policy",
    "hardware", "safety", "deployment", "execution", "reserved0")
CERT_U64 = (
    "evidence", "materialization_id", "provenance", "inference_identity",
    "inference_id", "result_identity", "schema_identity", "adapter_identity",
    "registered_schema_identity", "conformance_identity", "interface_identity",
    "interface_id", "embodiment_id", "action_space_id", "target_schema_identity")


class Certificate(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in CERT_U32]
    _fields_ += [(name, C.c_uint64) for name in CERT_U64]
    _fields_ += [("source_ids", C.c_uint64 * MAX), ("channel_ids", C.c_uint64 * MAX),
                 ("kinds", C.c_uint32 * MAX), ("units", C.c_uint32 * MAX),
                 ("values", C.c_double * MAX), ("lower", C.c_double * MAX),
                 ("upper", C.c_double * MAX)]


class Summary(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in (
        "size", "abi", "status", "accepted", "materialized", "abstained", "reason",
        "proposal_only", "target", "dimension", "adapter_conformant", "bounds",
        "runtime", "controller", "hardware", "safety", "execution")]
    _fields_ += [(name, C.c_uint64) for name in (
        "materialization_id", "inference_id", "interface_id", "embodiment_id",
        "action_space_id", "target_schema_identity")]


def identity(lib, value):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(value), C.POINTER(C.c_ubyte)), C.sizeof(value))


def run_target(lib, target):
    verified = r522.invoke(lib, target=target)
    assert verified[0] == 0 and verified[1].adapter_conformant
    conformance, manifest = verified[1], verified[8]

    schema = Schema()
    schema.size, schema.abi, schema.proposal, schema.revision = C.sizeof(Schema), 198, 1, 1
    schema.dimension, schema.numerical_mode, schema.layout = 4, 1, 1
    schema.evidence, schema.schema_id, schema.provenance, schema.seal = (
        536001, manifest.canonical_action_identity, 536002, 536003)
    kind = 2 if target == 1 else 5
    for i in range(4):
        coordinate = schema.coordinates[i]
        coordinate.size, coordinate.abi, coordinate.index = C.sizeof(Coordinate), 198, i
        coordinate.kind, coordinate.entity_kind, coordinate.component_index = kind, 1, i
        coordinate.unit, coordinate.entity_id, coordinate.coordinate_id = 3, 536010 + i, 536020 + i
        coordinate.lower, coordinate.upper = -10.0, 10.0
    schema_identity = identity(lib, schema)

    inference = Inference()
    inference.size, inference.abi, inference.accepted, inference.status = C.sizeof(Inference), 198, 1, 1
    inference.complete, inference.revision, inference.target = 1, 1, target
    inference.dimensions_valid = inference.finite = inference.unused_zero = 1
    inference.proposal_only, inference.inference_id, inference.result_identity = 1, 536030 + target, 536031 + target
    inference.schema_identity = schema_identity
    inference.output.size, inference.output.action_dimension = C.sizeof(ProviderOutput), 4
    for i, value in enumerate((1.5, -2.0, 0.25, 4.0)):
        inference.output.action[i] = value

    interface = Interface()
    interface.size, interface.abi, interface.proposal, interface.revision = C.sizeof(Interface), 199, 1, 1
    interface.available, interface.target, interface.dimension = 1, target, 4
    interface.evidence, interface.interface_id, interface.provenance, interface.seal = 536040, 536041 + target, 536042, 536043
    interface.adapter_identity = identity(lib, manifest)
    interface.conformance_identity = identity(lib, conformance)
    interface.schema_identity = schema_identity
    interface.target_schema_identity = manifest.target_action_identity
    interface.registered_schema_identity = manifest.canonical_action_identity
    interface.embodiment_id, interface.action_space_id = 536050 + target, 536060 + target
    for i in range(4):
        axis = interface.axes[i]
        axis.size, axis.abi, axis.target_index = C.sizeof(Axis), 199, i
        axis.kind, axis.unit, axis.channel_id = kind, 3, 536070 + target * 10 + i

    request = Request()
    request.size, request.abi, request.proposal, request.revision = C.sizeof(Request), 199, 1, 1
    request.evidence, request.materialization_id, request.provenance = 536080, 536081 + target, 536082
    request.expected_inference, request.expected_schema = identity(lib, inference), schema_identity
    request.expected_adapter, request.expected_conformance = identity(lib, manifest), identity(lib, conformance)
    request.expected_interface = identity(lib, interface)
    request.inference, request.schema = C.pointer(inference), C.pointer(schema)
    request.adapter, request.conformance, request.interface = C.pointer(manifest), C.pointer(conformance), C.pointer(interface)
    certificate, summary = Certificate(), Summary()
    code = lib.wm_materialize_live_embodiment_action(C.byref(request), C.byref(certificate), C.byref(summary))
    expected = (1.5, -2.0, 0.25, 4.0)
    passed = (code == 0 and certificate.materialized and summary.materialized and
              tuple(certificate.values[:4]) == expected and certificate.proposal_only and
              not any((certificate.runtime, certificate.controller, certificate.policy,
                       certificate.hardware, certificate.safety, certificate.deployment,
                       certificate.execution)))
    return passed, certificate, manifest, conformance


def main():
    dll = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build-round536/Release/worldmodel_action_filter.dll"
    lib = C.CDLL(str(dll))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_verify_embodiment_adapter_conformance.restype = C.c_uint32
    lib.wm_materialize_live_embodiment_action.restype = C.c_uint32
    robot = run_target(lib, 1)
    virtual = run_target(lib, 2)
    report = {
        "round": 536,
        "result": "PASS" if robot[0] and virtual[0] else "FAIL",
        "real_abi186_certificate_join": True,
        "robot_materialized": robot[0],
        "virtual_materialized": virtual[0],
        "registered_and_content_schema_identities_distinct":
            robot[1].registered_schema_identity != robot[1].schema_identity,
        "execution_authorized": False,
        "project_complete": False,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
