from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE2_EVIDENCE = "efaae2e266d6f45d8503636d354a7b3e056fbe45bbb94fa3debd55fe7bdcfab1"
GATE2_RECEIPT = "022bb8f84baaefb92e4a5bdac7dbd8ef7ca0a846e98fd78a3f7b32ba008bf1b2"
POLICY_SHA256 = "79ae4169f5c309c1f419c57789e09c4832a6dcc787d9a165f2991b2be0f3c562"
LAW_SET_SHA256 = "5d3701e68fa85df90bcf81e244304c2a90c6cbdf004f9f9b8276f6c633ed8da7"
BINDINGS_SHA256 = "8cc993eea268ea62e8588e8e08321836aac320b0de5d0656d12b8eb7fbde9517"


class PhysicalLawIntervalError(ValueError):
    pass


def _down(value: float) -> float:
    if not math.isfinite(value):
        raise PhysicalLawIntervalError("nonfinite arithmetic result")
    return math.nextafter(value, -math.inf)


def _up(value: float) -> float:
    if not math.isfinite(value):
        raise PhysicalLawIntervalError("nonfinite arithmetic result")
    return math.nextafter(value, math.inf)


@dataclass(frozen=True)
class I:
    lo: float
    hi: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.lo) or not math.isfinite(self.hi) or self.lo > self.hi:
            raise PhysicalLawIntervalError("invalid interval endpoint")

    def add(self, other: "I") -> "I":
        return I(_down(self.lo + other.lo), _up(self.hi + other.hi))

    def sub(self, other: "I") -> "I":
        return I(_down(self.lo - other.hi), _up(self.hi - other.lo))

    def neg(self) -> "I":
        return I(_down(-self.hi), _up(-self.lo))

    def mul(self, other: "I") -> "I":
        values = (self.lo * other.lo, self.lo * other.hi, self.hi * other.lo, self.hi * other.hi)
        if not all(math.isfinite(value) for value in values):
            raise PhysicalLawIntervalError("multiplication overflow")
        return I(_down(min(values)), _up(max(values)))

    def reciprocal(self) -> "I":
        if self.lo <= 0.0 <= self.hi:
            raise PhysicalLawIntervalError("division interval contains zero")
        values = (1.0 / self.lo, 1.0 / self.hi)
        return I(_down(min(values)), _up(max(values)))

    def div(self, other: "I") -> "I":
        return self.mul(other.reciprocal())

    def square(self) -> "I":
        lower = 0.0 if self.lo <= 0.0 <= self.hi else min(self.lo * self.lo, self.hi * self.hi)
        upper = max(self.lo * self.lo, self.hi * self.hi)
        if not math.isfinite(upper):
            raise PhysicalLawIntervalError("power overflow")
        return I(0.0 if lower == 0.0 else _down(lower), _up(upper))

    def power(self, exponent: int) -> "I":
        if not isinstance(exponent, int):
            raise PhysicalLawIntervalError("noninteger power")
        if exponent == 0:
            return I(1.0, 1.0)
        if exponent < 0:
            return self.power(-exponent).reciprocal()
        result = I(1.0, 1.0)
        base, remaining = self, exponent
        while remaining:
            if remaining & 1:
                result = result.mul(base)
            remaining //= 2
            if remaining:
                base = base.mul(base)
        return result

    def sqrt(self) -> "I":
        if self.lo < 0.0:
            raise PhysicalLawIntervalError("sqrt domain not certified")
        lo = math.sqrt(self.lo); hi = math.sqrt(self.hi)
        return I(0.0 if lo == 0.0 else _down(lo), _up(hi))

    def log(self) -> "I":
        if self.lo <= 0.0:
            raise PhysicalLawIntervalError("log domain not certified")
        return I(_down(math.log(self.lo)), _up(math.log(self.hi)))

    def exp(self) -> "I":
        try:
            lo, hi = math.exp(self.lo), math.exp(self.hi)
        except OverflowError as error:
            raise PhysicalLawIntervalError("exp range not finite") from error
        if not math.isfinite(lo) or not math.isfinite(hi):
            raise PhysicalLawIntervalError("exp range not finite")
        return I(0.0 if lo == 0.0 else _down(lo), _up(hi))

    def absolute(self) -> "I":
        lower = 0.0 if self.lo <= 0.0 <= self.hi else min(abs(self.lo), abs(self.hi))
        return I(lower, _up(max(abs(self.lo), abs(self.hi))))

    def hull(self, other: "I") -> "I":
        return I(min(self.lo, other.lo), max(self.hi, other.hi))

    def as_list(self) -> list[float]:
        return [self.lo, self.hi]


Value = tuple[I, ...]


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise PhysicalLawIntervalError("JSON input differs") from error
    if not isinstance(value, dict):
        raise PhysicalLawIntervalError("JSON root differs")
    return value


def _identity(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _verified_gate2(path: Path) -> dict[str, Any]:
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != "worldmodel.round657.dimension-dag-validation-evidence.v1" or value.get("status") != "pass" or value.get("checks_passed") != 16 or stored != GATE2_EVIDENCE or stored != _identity(unsigned) or value.get("dimension_dag_validation_receipt_id") != GATE2_RECEIPT or value.get("physical_execution_authorized") is not False:
        raise PhysicalLawIntervalError("Gate 2 evidence differs")
    return value


def _parse_value(raw: Any, components: int) -> Value:
    rows = raw if components else [raw]
    if not isinstance(rows, list) or len(rows) != (components or 1):
        raise PhysicalLawIntervalError("binding component count differs")
    result = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 2 or any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in row):
            raise PhysicalLawIntervalError("binding interval differs")
        result.append(I(float(row[0]), float(row[1])))
    return tuple(result)


def _serialize(value: Value) -> list[Any]:
    rows = [item.as_list() for item in value]
    return rows if len(rows) > 1 else rows[0]


def _componentwise(left: Value, right: Value, operation) -> Value:
    if len(left) != len(right):
        raise PhysicalLawIntervalError("component mismatch during evaluation")
    return tuple(operation(a, b) for a, b in zip(left, right))


def _scalar_vector(left: Value, right: Value, operation) -> Value:
    if len(left) == len(right):
        return _componentwise(left, right, operation)
    if len(left) == 1:
        return tuple(operation(left[0], item) for item in right)
    if len(right) == 1:
        return tuple(operation(item, right[0]) for item in left)
    raise PhysicalLawIntervalError("unsupported vector arithmetic")


def _eval_operator(operator: str, values: list[Value], exponent: int | None = None) -> tuple[Value, str]:
    if operator == "negate": return tuple(item.neg() for item in values[0]), "finite"
    if operator == "absolute_value": return tuple(item.absolute() for item in values[0]), "finite"
    if operator == "add": return _componentwise(values[0], values[1], I.add), "finite"
    if operator == "subtract": return _componentwise(values[0], values[1], I.sub), "finite"
    if operator == "multiply": return _scalar_vector(values[0], values[1], I.mul), "finite_product"
    if operator == "divide": return _scalar_vector(values[0], values[1], I.div), "divisor_excludes_zero"
    if operator == "integer_power": return tuple(item.power(exponent) for item in values[0]), "integer_power_defined"
    if operator == "sqrt": return tuple(item.sqrt() for item in values[0]), "argument_nonnegative"
    if operator == "exp": return tuple(item.exp() for item in values[0]), "finite_exp_range"
    if operator == "log": return tuple(item.log() for item in values[0]), "argument_strictly_positive"
    if operator == "minimum": return _componentwise(values[0], values[1], lambda a, b: I(min(a.lo, b.lo), min(a.hi, b.hi))), "finite"
    if operator == "maximum": return _componentwise(values[0], values[1], lambda a, b: I(max(a.lo, b.lo), max(a.hi, b.hi))), "finite"
    if operator == "clamp":
        if not (len(values[0]) == len(values[1]) == len(values[2])): raise PhysicalLawIntervalError("clamp component mismatch")
        result = []
        for value, lower, upper in zip(*values):
            if lower.hi > upper.lo: raise PhysicalLawIntervalError("clamp bound order not certified")
            # clamp(x,l,u)=max(l,min(x,u)) is monotone in all three arguments.
            result.append(I(max(lower.lo, min(value.lo, upper.lo)), max(lower.hi, min(value.hi, upper.hi))))
        return tuple(result), "clamp_bounds_ordered"
    if operator == "dot":
        products = _componentwise(values[0], values[1], I.mul); total = I(0.0, 0.0)
        for item in products: total = total.add(item)
        return (total,), "finite_dot"
    if operator == "sum":
        total = I(0.0, 0.0)
        for item in values[0]: total = total.add(item)
        return (total,), "finite_sum"
    if operator == "squared_norm":
        total = I(0.0, 0.0)
        for item in values[0]: total = total.add(item.square())
        return (total,), "nonnegative_squared_norm"
    raise PhysicalLawIntervalError("unsupported operator")


def compile_interval_evaluation(gate2_evidence_path: Path, policy_path: Path, law_set_path: Path, bindings_path: Path, *, enforce_frozen_inputs: bool = True) -> dict[str, Any]:
    gate2 = _verified_gate2(gate2_evidence_path)
    hashes = (hashlib.sha256(policy_path.read_bytes()).hexdigest(), hashlib.sha256(law_set_path.read_bytes()).hexdigest(), hashlib.sha256(bindings_path.read_bytes()).hexdigest())
    if enforce_frozen_inputs and hashes != (POLICY_SHA256, LAW_SET_SHA256, BINDINGS_SHA256):
        raise PhysicalLawIntervalError("frozen Gate 3 input differs")
    policy, laws, bindings = _load(policy_path), _load(law_set_path), _load(bindings_path)
    if policy.get("round_657_gate2_evidence_identity") != gate2["evidence_identity"] or policy.get("round_657_gate2_receipt_id") != gate2["dimension_dag_validation_receipt_id"]:
        raise PhysicalLawIntervalError("Gate 3 lineage differs")
    descriptors = {item["symbol"]: len(item["component_order"]) for item in laws["quantity_registry"] + laws["parameter_registry"]}
    quantity_values = {name: _parse_value(raw, descriptors[name]) for name, raw in bindings.get("quantity_intervals", {}).items() if name in descriptors}
    parameter_values = {name: _parse_value(raw, descriptors[name]) for name, raw in bindings.get("parameter_intervals", {}).items() if name in descriptors}
    if set(quantity_values) != {item["symbol"] for item in laws["quantity_registry"]} or set(parameter_values) != {item["symbol"] for item in laws["parameter_registry"]}:
        raise PhysicalLawIntervalError("binding registry incomplete")
    certificates, scalar_count = [], 0
    for law in sorted(laws["laws"], key=lambda item: item["law_id"]):
        nodes = {item["node_id"]: item for item in law["nodes"]}; memo: dict[str, Value] = {}; domains: dict[str, str] = {}; order: list[str] = []
        def evaluate(node_id: str) -> Value:
            nonlocal scalar_count
            if node_id in memo: return memo[node_id]
            node = nodes[node_id]; kind = node["kind"]
            if kind == "quantity_reference": value, domain = quantity_values[node["symbol"]], "finite_ordered_input"
            elif kind == "parameter_reference": value, domain = parameter_values[node["symbol"]], "finite_ordered_parameter"
            elif kind == "constant":
                if node["symbol"] not in bindings.get("constant_intervals", {}): raise PhysicalLawIntervalError("constant binding missing")
                value, domain = _parse_value(bindings["constant_intervals"][node["symbol"]], len(node["component_order"])), "finite_ordered_constant"
            elif kind == "time_derivative":
                evaluate(node["inputs"][0]); key = f'{law["law_id"]}:{node["inputs"][0]}:{node["order"]}'
                if key not in bindings.get("time_derivative_intervals", {}): raise PhysicalLawIntervalError("derivative binding missing")
                source_components = len(memo[node["inputs"][0]])
                value, domain = _parse_value(bindings["time_derivative_intervals"][key], source_components), "declared_derivative_enclosure"
            elif kind == "piecewise":
                branch_values = [evaluate(item) for item in node["inputs"]]; conditions = [evaluate(item) for item in node["conditions"]]
                possible = []
                for index, condition in enumerate(conditions):
                    if len(condition) != 1 or condition[0].lo < 0 or condition[0].hi > 1: raise PhysicalLawIntervalError("piecewise boolean domain differs")
                    if condition[0].hi > 0: possible.append(branch_values[index])
                    if condition[0].lo >= 1: break
                else: possible.append(branch_values[-1])
                value = possible[0]
                for candidate in possible[1:]: value = _componentwise(value, candidate, I.hull)
                domain = "all_feasible_branches_hulled"
            else:
                children = [evaluate(item) for item in node.get("inputs", [])]
                value, domain = _eval_operator(node["operator"], children, node.get("exponent"))
            scalar_count += len(value)
            if scalar_count > policy["resource_bounds"]["maximum_scalar_intervals"] or len(value) > policy["resource_bounds"]["maximum_components_per_value"]: raise PhysicalLawIntervalError("interval resource budget exhausted")
            memo[node_id] = value; domains[node_id] = domain; order.append(node_id); return value
        outputs = []
        for output in law["outputs"]:
            value = evaluate(output["node_id"]); row = {"symbol": output["symbol"], "node_id": output["node_id"], "interval": _serialize(value), "domain_certified": True}; row["output_interval_certificate_id"] = _identity(row); outputs.append(row)
        node_rows = [{"node_id": node_id, "interval": _serialize(memo[node_id]), "domain_obligation": domains[node_id], "domain_certified": True} for node_id in order]
        certificate = {"law_id": law["law_id"], "node_intervals": node_rows, "outputs": outputs, "all_bounds_finite": True, "all_domains_certified": True, "outward_rounding_applied": True}
        certificate["law_interval_certificate_id"] = _identity(certificate); certificates.append(certificate)
    result: dict[str, Any] = {"schema":"worldmodel.round657.interval-evaluation.v1","status":"seven_law_families_interval_and_domain_certified","round_657_gate2_evidence_identity":gate2["evidence_identity"],"round_657_gate2_receipt_id":gate2["dimension_dag_validation_receipt_id"],"law_certificates":certificates,"counts":{"law_count":len(certificates),"node_interval_count":sum(len(item["node_intervals"]) for item in certificates),"output_interval_count":sum(len(item["outputs"]) for item in certificates),"scalar_interval_count":scalar_count},"outward_rounded_interval_evaluation_executed":True,"domain_proof_executed":True,"symbolic_differentiation_executed":False,"certified_operator_emitted":False,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False}
    if len(canonical(result)) > policy["resource_bounds"]["maximum_certificate_bytes"]: raise PhysicalLawIntervalError("certificate resource budget exhausted")
    result["interval_evaluation_receipt_id"] = _identity(result)
    return result


__all__ = ["I", "PhysicalLawIntervalError", "compile_interval_evaluation"]
