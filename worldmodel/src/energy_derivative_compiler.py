from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.physical_law_interval_evaluator import I, PhysicalLawIntervalError, _parse_value
from src.variable_scene_reasoning_contract import canonical

GATE3_EVIDENCE = "753cbc208056863bda28e2e6f5d4f7105aeb516f7abe915de1a03aca7ad14fa8"
GATE3_RECEIPT = "b1dc5b333c09b6018e5751f17e1d806448a43f7f69579a003a86bb61c11d3997"
POLICY_SHA256 = "cbce4fbb85c17341985065f2d27fc8f3acacf7e750b8ac99922005fac496e82e"
REQUEST_SHA256 = "25cafacfb145f55842ec6cc736e2c16c83cbfd6c6d3b6c8e878abee1f967aaad"
LAW_SET_SHA256 = "5d3701e68fa85df90bcf81e244304c2a90c6cbdf004f9f9b8276f6c633ed8da7"
BINDINGS_SHA256 = "8cc993eea268ea62e8588e8e08321836aac320b0de5d0656d12b8eb7fbde9517"


class EnergyDerivativeError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error: raise EnergyDerivativeError("JSON input differs") from error
    if not isinstance(value, dict): raise EnergyDerivativeError("JSON root differs")
    return value


def _identity(value: Any) -> str: return hashlib.sha256(canonical(value)).hexdigest()


def _verified_gate3(path: Path) -> dict[str, Any]:
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != "worldmodel.round657.interval-evaluation-evidence.v1" or value.get("status") != "pass" or value.get("checks_passed") != 16 or stored != GATE3_EVIDENCE or stored != _identity(unsigned) or value.get("interval_evaluation_receipt_id") != GATE3_RECEIPT or value.get("physical_execution_authorized") is not False:
        raise EnergyDerivativeError("Gate 3 evidence differs")
    return value


def _constant(value: float) -> dict[str, Any]: return {"op":"constant","value":float(value)}
def _is_constant(expr: dict[str, Any], value: float) -> bool: return expr.get("op") == "constant" and expr.get("value") == float(value)


def _unary(op: str, value: dict[str, Any]) -> dict[str, Any]:
    if op == "negate":
        if _is_constant(value, 0): return value
        if value.get("op") == "constant": return _constant(-value["value"])
        if value.get("op") == "negate": return value["input"]
    return {"op":op,"input":value}


def _binary(op: str, left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    if op == "add":
        if _is_constant(left, 0): return right
        if _is_constant(right, 0): return left
    if op == "subtract":
        if _is_constant(right, 0): return left
        if left == right: return _constant(0)
    if op == "multiply":
        if _is_constant(left, 0) or _is_constant(right, 0): return _constant(0)
        if _is_constant(left, 1): return right
        if _is_constant(right, 1): return left
    return {"op":op,"left":left,"right":right}


def _differentiate(expr: dict[str, Any], variable: str) -> dict[str, Any]:
    op = expr["op"]
    if op == "constant": return _constant(0)
    if op == "symbol": return _constant(1 if expr["name"] == variable else 0)
    if op == "negate": return _unary("negate", _differentiate(expr["input"], variable))
    if op == "add": return _binary("add", _differentiate(expr["left"], variable), _differentiate(expr["right"], variable))
    if op == "subtract": return _binary("subtract", _differentiate(expr["left"], variable), _differentiate(expr["right"], variable))
    if op == "multiply":
        return _binary("add", _binary("multiply", _differentiate(expr["left"], variable), expr["right"]), _binary("multiply", expr["left"], _differentiate(expr["right"], variable)))
    if op == "integer_power":
        exponent = expr["exponent"]
        return _binary("multiply", _binary("multiply", _constant(exponent), {"op":"integer_power","input":expr["input"],"exponent":exponent-1}), _differentiate(expr["input"], variable))
    raise EnergyDerivativeError("unsupported symbolic derivative operator")


def _evaluate(expr: dict[str, Any], symbols: dict[str, I]) -> I:
    op = expr["op"]
    if op == "constant": return I(expr["value"], expr["value"])
    if op == "symbol":
        if expr["name"] not in symbols: raise EnergyDerivativeError("derivative symbol binding missing")
        return symbols[expr["name"]]
    if op == "negate": return _evaluate(expr["input"], symbols).neg()
    if op == "add": return _evaluate(expr["left"], symbols).add(_evaluate(expr["right"], symbols))
    if op == "subtract": return _evaluate(expr["left"], symbols).sub(_evaluate(expr["right"], symbols))
    if op == "multiply": return _evaluate(expr["left"], symbols).mul(_evaluate(expr["right"], symbols))
    if op == "integer_power": return _evaluate(expr["input"], symbols).power(expr["exponent"])
    raise EnergyDerivativeError("unsupported derivative evaluation operator")


def _point(expr: dict[str, Any], symbols: dict[str, float]) -> float:
    op = expr["op"]
    if op == "constant": return float(expr["value"])
    if op == "symbol": return symbols[expr["name"]]
    if op == "negate": return -_point(expr["input"], symbols)
    if op == "add": return _point(expr["left"], symbols) + _point(expr["right"], symbols)
    if op == "subtract": return _point(expr["left"], symbols) - _point(expr["right"], symbols)
    if op == "multiply": return _point(expr["left"], symbols) * _point(expr["right"], symbols)
    if op == "integer_power": return _point(expr["input"], symbols) ** expr["exponent"]
    raise EnergyDerivativeError("unsupported point operator")


def _expressions(law: dict[str, Any], components: dict[str, list[str]]) -> tuple[dict[str, Any], list[str]]:
    nodes = {node["node_id"]:node for node in law["nodes"]}; memo: dict[str,list[dict[str,Any]]] = {}; origins: list[str] = []
    def lower(node_id: str) -> list[dict[str, Any]]:
        if node_id in memo: return memo[node_id]
        node=nodes[node_id];kind=node["kind"];origins.append(node_id)
        if kind in ("quantity_reference","parameter_reference"):
            names=components[node["symbol"]] or [""]; value=[{"op":"symbol","name":f'{kind}:{node["symbol"]}:{name}'} for name in names]
        elif kind == "constant": value=[_constant(0.0)]
        else:
            children=[lower(item) for item in node.get("inputs",[])]
            operator=node.get("operator")
            if operator in ("add","subtract") and len(children)==2 and len(children[0])==len(children[1]): value=[_binary(operator,a,b) for a,b in zip(*children)]
            elif operator == "multiply" and len(children)==2:
                if len(children[0])==1: value=[_binary("multiply",children[0][0],item) for item in children[1]]
                elif len(children[1])==1: value=[_binary("multiply",item,children[1][0]) for item in children[0]]
                else: raise EnergyDerivativeError("vector product cannot lower")
            elif operator == "squared_norm" and len(children)==1:
                total=_constant(0)
                for item in children[0]: total=_binary("add",total,{"op":"integer_power","input":item,"exponent":2})
                value=[total]
            elif operator == "negate" and len(children)==1: value=[_unary("negate",item) for item in children[0]]
            else: raise EnergyDerivativeError("energy contains unsupported or nonsmooth operator")
        memo[node_id]=value;return value
    output=lower(law["outputs"][0]["node_id"])
    if len(output)!=1: raise EnergyDerivativeError("energy output is not scalar")
    return output[0],origins


def compile_energy_derivatives(gate3_evidence_path: Path, policy_path: Path, law_set_path: Path, bindings_path: Path, request_path: Path, *, enforce_frozen_inputs: bool = True) -> dict[str, Any]:
    gate3=_verified_gate3(gate3_evidence_path)
    hashes=tuple(hashlib.sha256(path.read_bytes()).hexdigest() for path in (policy_path,request_path,law_set_path,bindings_path))
    if enforce_frozen_inputs and hashes != (POLICY_SHA256,REQUEST_SHA256,LAW_SET_SHA256,BINDINGS_SHA256): raise EnergyDerivativeError("frozen Gate 4 input differs")
    policy,laws,bindings,request=map(_load,(policy_path,law_set_path,bindings_path,request_path))
    if policy.get("round_657_gate3_evidence_identity")!=gate3["evidence_identity"] or policy.get("round_657_gate3_receipt_id")!=gate3["interval_evaluation_receipt_id"]: raise EnergyDerivativeError("Gate 4 lineage differs")
    law_matches=[law for law in laws["laws"] if law["law_id"]==request.get("law_id")]
    if len(law_matches)!=1 or law_matches[0]["law_family"]!="energy": raise EnergyDerivativeError("energy law selection differs")
    law=law_matches[0];outputs=[output for output in law["outputs"] if output["symbol"]==request.get("energy_output_symbol")]
    if len(outputs)!=1 or outputs[0]["component_order"]: raise EnergyDerivativeError("scalar energy output differs")
    descriptors={item["symbol"]:item for item in laws["quantity_registry"]+laws["parameter_registry"]}
    variable=request.get("differentiate_with_respect_to")
    if variable not in law["inputs"] or variable not in descriptors or not descriptors[variable]["component_order"] or descriptors[variable]["frame"]!=request.get("frame") or descriptors[variable]["component_order"]!=request.get("component_order"): raise EnergyDerivativeError("position derivative variable differs")
    energy_dimension=outputs[0]["dimension_vector"];variable_dimension=descriptors[variable]["dimension_vector"]
    gradient_dimension=[a-b for a,b in zip(energy_dimension,variable_dimension)];hessian_dimension=[a-b for a,b in zip(gradient_dimension,variable_dimension)]
    if gradient_dimension!=request.get("gradient_dimension_vector") or hessian_dimension!=request.get("hessian_dimension_vector"): raise EnergyDerivativeError("derivative dimensions differ")
    components={symbol:item["component_order"] for symbol,item in descriptors.items()};energy,origins=_expressions(law,components)
    variables=[f'quantity_reference:{variable}:{component}' for component in request["component_order"]]
    gradient=[_differentiate(energy,item) for item in variables];hessian=[[_differentiate(item,variable_name) for variable_name in variables] for item in gradient]
    force=[_unary("negate",item) for item in gradient];tangent=[[_unary("negate",item) for item in row] for row in hessian]
    symbols:dict[str,I]={}
    for registry_key,prefix in (("quantity_intervals","quantity_reference"),("parameter_intervals","parameter_reference")):
        for symbol,raw in bindings[registry_key].items():
            values=_parse_value(raw,len(descriptors[symbol]["component_order"]));names=descriptors[symbol]["component_order"] or [""]
            for name,value in zip(names,values):symbols[f"{prefix}:{symbol}:{name}"]=value
    force_intervals=[_evaluate(item,symbols).as_list() for item in force];hessian_intervals=[[_evaluate(item,symbols).as_list() for item in row] for row in hessian];tangent_intervals=[[_evaluate(item,symbols).as_list() for item in row] for row in tangent]
    point_symbols={name:(value.lo+value.hi)/2 for name,value in symbols.items()};qnames=variables
    fd=policy["finite_difference"];hg=fd["gradient_step_m"];hh=fd["hessian_step_m"]
    def shifted(name:str,amount:float): value=dict(point_symbols);value[name]+=amount;return value
    gradient_fd=[(_point(energy,shifted(name,hg))-_point(energy,shifted(name,-hg)))/(2*hg) for name in qnames]
    gradient_exact=[_point(item,point_symbols) for item in gradient]
    hessian_fd=[]
    e0=_point(energy,point_symbols)
    for i,left in enumerate(qnames):
        row=[]
        for j,right in enumerate(qnames):
            if i==j: row.append((_point(energy,shifted(left,hh))-2*e0+_point(energy,shifted(left,-hh)))/(hh*hh))
            else:
                values=[]
                for a,b in ((hh,hh),(hh,-hh),(-hh,hh),(-hh,-hh)):
                    point=dict(point_symbols);point[left]+=a;point[right]+=b;values.append(_point(energy,point))
                row.append((values[0]-values[1]-values[2]+values[3])/(4*hh*hh))
        hessian_fd.append(row)
    hessian_exact=[[_point(item,point_symbols) for item in row] for row in hessian]
    grad_error=max(abs(a-b) for a,b in zip(gradient_exact,gradient_fd));hess_error=max(abs(hessian_exact[i][j]-hessian_fd[i][j]) for i in range(len(qnames)) for j in range(len(qnames)))
    if grad_error>fd["maximum_gradient_absolute_error_n"] or hess_error>fd["maximum_hessian_absolute_error_n_m"]: raise EnergyDerivativeError("finite difference derivative check differs")
    if any(hessian[i][j]!=hessian[j][i] for i in range(len(qnames)) for j in range(len(qnames))): raise EnergyDerivativeError("symbolic Hessian is not symmetric")
    derivative_dags={"energy":energy,"gradient":gradient,"force":force,"hessian":hessian,"force_tangent":tangent}
    semantic_law={**law,"nodes":sorted(law["nodes"],key=lambda item:item["node_id"])}
    result:dict[str,Any]={"schema":"worldmodel.round657.energy-derivative-certificate.v1","status":"potential_energy_force_hessian_tangent_certified","round_657_gate3_evidence_identity":gate3["evidence_identity"],"round_657_gate3_receipt_id":gate3["interval_evaluation_receipt_id"],"request_id":request["request_id"],"law_id":law["law_id"],"source_law_semantic_identity":_identity(semantic_law),"source_expression_node_ids":origins,"differentiate_with_respect_to":variable,"component_order":request["component_order"],"frame":request["frame"],"energy_dimension_vector":energy_dimension,"gradient_force_dimension_vector":gradient_dimension,"hessian_tangent_dimension_vector":hessian_dimension,"derivative_dags":derivative_dags,"derivative_dag_identity":_identity(derivative_dags),"force_intervals":force_intervals,"hessian_intervals":hessian_intervals,"force_tangent_intervals":tangent_intervals,"finite_difference":{"gradient_exact":gradient_exact,"gradient_approximation":gradient_fd,"maximum_gradient_absolute_error":grad_error,"hessian_exact":hessian_exact,"hessian_approximation":hessian_fd,"maximum_hessian_absolute_error":hess_error},"same_expression_dag_lineage_verified":True,"symbolic_gradient_executed":True,"symbolic_hessian_executed":True,"derivative_dimensions_verified":True,"hessian_symmetry_verified":True,"interval_derivative_enclosure_executed":True,"certified_derivative_operator_emitted":True,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["energy_derivative_receipt_id"]=_identity(result);return result


__all__=["EnergyDerivativeError","compile_energy_derivatives"]
