from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE1_EVIDENCE = "903291097a986b03243bb4ffe21df2fa1d028c11aa503b8a1e728eb40bd2752b"
GATE1_RECEIPT = "d2fd54b5745909da9eb007c8ae6f400ab75a1c4596b4e93d1933f53883299a7b"
POLICY_SHA256 = "70f6d0e8a5e19f06adb4406a45490c4d39cce0a1499efe101f9119f9739ab6d0"
LAW_SET_SHA256 = "5d3701e68fa85df90bcf81e244304c2a90c6cbdf004f9f9b8276f6c633ed8da7"
ZERO = (0, 0, 0, 0, 0, 0, 0)


class DimensionDagValidationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise DimensionDagValidationError("JSON input differs") from error
    if not isinstance(value, dict):
        raise DimensionDagValidationError("JSON root differs")
    return value


def _identity(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _self_valid(value: dict[str, Any], key: str) -> bool:
    unsigned = dict(value); stored = unsigned.pop(key, None)
    return stored == _identity(unsigned)


def _descriptor(value: dict[str, Any]) -> tuple[tuple[int, ...], str | None, tuple[str, ...]]:
    if set(value) != {"symbol", "dimension_vector", "frame", "component_order"} or not isinstance(value["symbol"], str) or len(value["dimension_vector"]) != 7 or any(not isinstance(item, int) for item in value["dimension_vector"]) or not isinstance(value["component_order"], list):
        raise DimensionDagValidationError("quantity or parameter descriptor differs")
    return tuple(value["dimension_vector"]), value["frame"], tuple(value["component_order"])


def _same(left, right, message: str):
    if left != right:
        raise DimensionDagValidationError(message)
    return left


def compile_dimension_dag_validation(gate1_evidence_path: Path, policy_path: Path, law_set_path: Path, *, enforce_frozen_inputs: bool = True) -> dict[str, Any]:
    gate1 = _load(gate1_evidence_path)
    if not (gate1.get("schema") == "worldmodel.round657.physical-law-compiler-contract-evidence.v1" and gate1.get("status") == "pass" and gate1.get("evidence_identity") == GATE1_EVIDENCE and gate1.get("physical_law_compiler_contract_receipt_id") == GATE1_RECEIPT and gate1.get("physical_execution_authorized") is False and _self_valid(gate1, "evidence_identity")):
        raise DimensionDagValidationError("Gate 1 evidence differs")
    if enforce_frozen_inputs and (hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256 or hashlib.sha256(law_set_path.read_bytes()).hexdigest() != LAW_SET_SHA256):
        raise DimensionDagValidationError("frozen Gate 2 input differs")
    policy, law_set = _load(policy_path), _load(law_set_path)
    quantities = {item["symbol"]: _descriptor(item) for item in law_set.get("quantity_registry", [])}
    parameters = {item["symbol"]: _descriptor(item) for item in law_set.get("parameter_registry", [])}
    if len(quantities) != len(law_set["quantity_registry"]) or len(parameters) != len(law_set["parameter_registry"]):
        raise DimensionDagValidationError("duplicate symbol")
    laws = law_set.get("laws")
    if not isinstance(laws, list) or len(laws) > policy["resource_bounds"]["maximum_laws"] or {law.get("law_family") for law in laws} != set(policy["required_law_families"]):
        raise DimensionDagValidationError("law registry differs")
    laws = sorted(laws, key=lambda item: item.get("law_id", ""))
    law_certificates = []
    all_operators, all_kinds = set(), set()
    for law in laws:
        if set(law) != {"law_id", "law_family", "inputs", "parameters", "nodes", "outputs"} or any(symbol not in quantities for symbol in law["inputs"]) or any(symbol not in parameters for symbol in law["parameters"]):
            raise DimensionDagValidationError("law fields or symbols differ")
        nodes = law["nodes"]
        if not nodes or len(nodes) > policy["resource_bounds"]["maximum_nodes_per_law"]:
            raise DimensionDagValidationError("node budget differs")
        by_id = {node.get("node_id"): node for node in nodes}
        if None in by_id or len(by_id) != len(nodes):
            raise DimensionDagValidationError("duplicate node")
        visiting, inferred, order = set(), {}, []

        def infer(node_id: str):
            if node_id in inferred:
                return inferred[node_id]
            if node_id in visiting or node_id not in by_id:
                raise DimensionDagValidationError("cycle or unknown node")
            visiting.add(node_id)
            node = by_id[node_id]; kind = node.get("kind"); all_kinds.add(kind)
            inputs = node.get("inputs", [])
            children = [infer(item) for item in inputs]
            if kind == "quantity_reference":
                if set(node) != {"node_id", "kind", "symbol"} or node["symbol"] not in quantities or node["symbol"] not in law["inputs"]: raise DimensionDagValidationError("quantity reference differs")
                result = quantities[node["symbol"]]
            elif kind == "parameter_reference":
                if set(node) != {"node_id", "kind", "symbol"} or node["symbol"] not in parameters or node["symbol"] not in law["parameters"]: raise DimensionDagValidationError("parameter reference differs")
                result = parameters[node["symbol"]]
            elif kind == "constant":
                result = _descriptor({key: node[key] for key in ("symbol", "dimension_vector", "frame", "component_order")})
            elif kind == "time_derivative":
                if len(children) != 1 or node.get("order") not in (1, 2): raise DimensionDagValidationError("derivative differs")
                dim, frame, components = children[0]; updated = list(dim); updated[2] -= node["order"]; result = (tuple(updated), frame, components)
            elif kind == "piecewise":
                conditions = node.get("conditions", [])
                if len(children) < 2 or len(conditions) != len(children) - 1: raise DimensionDagValidationError("piecewise differs")
                for condition in conditions:
                    cdim, cframe, ccomponents = infer(condition)
                    if cdim != ZERO or cframe is not None or ccomponents: raise DimensionDagValidationError("piecewise condition differs")
                result = children[0]
                if any(child != result for child in children[1:]): raise DimensionDagValidationError("piecewise branch mismatch")
            else:
                operator = node.get("operator"); all_operators.add(operator)
                if operator in ("negate", "absolute_value") and len(children) == 1: result = children[0]
                elif operator in ("add", "subtract", "minimum", "maximum") and len(children) == 2: result = _same(children[0], children[1], "equal-dimension operator mismatch")
                elif operator == "clamp" and len(children) == 3: result = _same(_same(children[0], children[1], "clamp mismatch"), children[2], "clamp mismatch")
                elif operator in ("multiply", "divide") and len(children) == 2:
                    a, b = children; dim = tuple(x + y if operator == "multiply" else x - y for x, y in zip(a[0], b[0])); vector = a if a[2] else b if b[2] else None
                    if a[2] and b[2]: raise DimensionDagValidationError("vector product requires dot")
                    result = (dim, None if vector is None else vector[1], () if vector is None else vector[2])
                elif operator == "integer_power" and len(children) == 1 and isinstance(node.get("exponent"), int):
                    a = children[0]; result = (tuple(value * node["exponent"] for value in a[0]), a[1] if a[2] else None, a[2])
                elif operator == "dot" and len(children) == 2:
                    a, b = children
                    if not a[2] or a[1:] != b[1:]: raise DimensionDagValidationError("dot frame or components differ")
                    result = (tuple(x + y for x, y in zip(a[0], b[0])), None, ())
                elif operator in ("sum", "squared_norm") and len(children) == 1:
                    a = children[0]
                    if not a[2]: raise DimensionDagValidationError("reduction input differs")
                    result = (tuple(value * (2 if operator == "squared_norm" else 1) for value in a[0]), None, ())
                elif operator == "sqrt" and len(children) == 1:
                    a = children[0]
                    if any(value % 2 for value in a[0]): raise DimensionDagValidationError("sqrt dimension differs")
                    result = (tuple(value // 2 for value in a[0]), a[1], a[2])
                elif operator in ("exp", "log") and len(children) == 1:
                    if children[0] != (ZERO, None, ()): raise DimensionDagValidationError("transcendental input differs")
                    result = children[0]
                else: raise DimensionDagValidationError("unknown operator or arity")
            visiting.remove(node_id); inferred[node_id] = result; order.append(node_id); return result

        outputs = []
        for output in law["outputs"]:
            inferred_value = infer(output["node_id"])
            declared = (tuple(output["dimension_vector"]), output["frame"], tuple(output["component_order"]))
            if inferred_value != declared: raise DimensionDagValidationError("output declaration mismatch")
            row = {"symbol": output["symbol"], "node_id": output["node_id"], "dimension_vector": list(inferred_value[0]), "frame": inferred_value[1], "component_order": list(inferred_value[2])}; row["output_certificate_id"] = _identity(row); outputs.append(row)
        if set(inferred) != set(by_id): raise DimensionDagValidationError("unreachable node")
        node_rows = [{"node_id": node_id, "dimension_vector": list(inferred[node_id][0]), "frame": inferred[node_id][1], "component_order": list(inferred[node_id][2])} for node_id in order]
        certificate = {"law_id": law["law_id"], "law_family": law["law_family"], "topological_order": order, "node_certificates": node_rows, "outputs": outputs, "acyclic": True, "all_references_resolved": True, "all_nodes_reachable": True}
        certificate["law_certificate_id"] = _identity(certificate); law_certificates.append(certificate)
    counts = {"quantity_count": len(quantities), "parameter_count": len(parameters), "law_count": len(law_certificates), "expression_node_count": sum(len(item["node_certificates"]) for item in law_certificates), "output_count": sum(len(item["outputs"]) for item in law_certificates), "unique_operator_count": len(all_operators), "unique_node_kind_count": len(all_kinds)}
    if counts != policy["expected_counts"]: raise DimensionDagValidationError(f"compiled counts differ: {counts}")
    result: dict[str, Any] = {"schema": "worldmodel.round657.dimension-dag-validation.v1", "status": "seven_law_families_dimensionally_certified", "round_657_gate1_evidence_identity": gate1["evidence_identity"], "round_657_gate1_receipt_id": gate1["physical_law_compiler_contract_receipt_id"], "counts": counts, "law_certificates": law_certificates, "dimension_inference_executed": True, "reference_resolution_executed": True, "cycle_detection_executed": True, "numeric_expression_evaluation_executed": False, "symbolic_differentiation_executed": False, "certified_operator_emitted": False, "repository_fixture_only": True, "proposal_emitted": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["dimension_dag_validation_receipt_id"] = _identity(result); return result
