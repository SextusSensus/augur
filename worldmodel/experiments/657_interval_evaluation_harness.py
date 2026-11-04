from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.physical_law_interval_evaluator import I, PhysicalLawIntervalError, _eval_operator, compile_interval_evaluation
from src.variable_scene_reasoning_contract import canonical

GATE2 = ROOT / "data/round-657-dimension-dag-validation-evidence.json"
POLICY = ROOT / "specs/round657_gate3_interval_evaluation_policy.json"
LAWS = ROOT / "examples/round657_physical_law_compiler/seven-family-typed-laws.json"
BINDINGS = ROOT / "examples/round657_physical_law_compiler/interval-bindings.json"


def build(gate2: Path = GATE2, policy: Path = POLICY, laws: Path = LAWS, bindings: Path = BINDINGS, frozen: bool = True) -> dict:
    return compile_interval_evaluation(gate2, policy, laws, bindings, enforce_frozen_inputs=frozen)


def contains(interval, value) -> bool:
    if isinstance(value, list):
        return all(contains(i, v) for i, v in zip(interval, value))
    return interval[0] <= value <= interval[1]


def main() -> int:
    inputs = (GATE2, POLICY, LAWS, BINDINGS)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build(); certificates = {item["law_id"]: item for item in result["law_certificates"]}
    outputs = {law_id: row["outputs"][0]["interval"] for law_id, row in certificates.items()}
    checks: list[dict] = []
    def check(name: str, passed: bool) -> None: checks.append({"name": name, "passed": bool(passed)})

    check("gate2_dimension_dag_evidence_is_exact_and_self_verified", result["round_657_gate2_evidence_identity"] == "efaae2e266d6f45d8503636d354a7b3e056fbe45bbb94fa3debd55fe7bdcfab1" and result["round_657_gate2_receipt_id"] == "022bb8f84baaefb92e4a5bdac7dbd8ef7ca0a846e98fd78a3f7b32ba008bf1b2")
    check("all_seven_laws_thirty_nodes_and_seven_outputs_are_evaluated", result["counts"] == {"law_count":7,"node_interval_count":30,"output_interval_count":7,"scalar_interval_count":62} and len(certificates) == 7)
    check("every_node_and_output_has_a_finite_domain_certificate", all(law["all_bounds_finite"] and law["all_domains_certified"] and law["outward_rounding_applied"] and all(node["domain_certified"] for node in law["node_intervals"]) and all(output["domain_certified"] for output in law["outputs"]) for law in certificates.values()))
    check("declared_time_derivative_binding_is_preserved_as_an_enclosure", outputs["velocity-from-position"] == [[0.1,0.2],[-0.3,-0.1],[0.0,0.05]] and certificates["velocity-from-position"]["node_intervals"][-1]["domain_obligation"] == "declared_derivative_enclosure")
    check("elastic_potential_energy_interval_contains_endpoint_and_nominal_physics", contains(outputs["elastic-potential-energy"], 40*((1.0-1.5)**2+(2.0-2.4)**2+(.5-.7)**2)) and contains(outputs["elastic-potential-energy"], 42*((1.1-1.6)**2+(2.2-2.5)**2+(.6-.8)**2)))
    check("constitutive_damping_force_opposes_velocity_and_encloses_products", contains(outputs["linear-damping-force"], [-.18,-.66,-.12]) and contains(outputs["linear-damping-force"], [.12,-.36,.06]))
    check("constraint_squared_distance_encloses_correlated_endpoint_examples", contains(outputs["target-distance-squared"], (1.0-1.5)**2+(2.0-2.4)**2+(.5-.7)**2) and contains(outputs["target-distance-squared"], (1.1-1.6)**2+(2.2-2.5)**2+(.6-.8)**2))
    check("uncertain_piecewise_contact_hulls_every_feasible_branch", outputs["active-contact-gap"] == [-.002,.004] and certificates["active-contact-gap"]["node_intervals"][-1]["domain_obligation"] == "all_feasible_branches_hulled")
    check("componentwise_actuation_clamp_encloses_uncertain_limits", contains(outputs["bounded-force-command"], [-10.0,-4.0,-8.0]) and contains(outputs["bounded-force-command"], [10.5,5.5,2.0]))
    likelihood = math.exp(-((.2**2+.1**2+0.0**2)/.25))
    check("normalized_observation_exponential_is_finite_positive_and_enclosed", outputs["gaussian-position-likelihood"][0] > 0 and outputs["gaussian-position-likelihood"][1] >= 1 and contains(outputs["gaussian-position-likelihood"], likelihood))
    arithmetic_examples = (I(.1,.1).add(I(.2,.2)), I(.1,.1).mul(I(.2,.2)), I(2.,2.).div(I(3.,3.)), I(2.,2.).sqrt(), I(-.5,-.5).exp())
    exact_examples = (.3, .02, 2./3., math.sqrt(2.), math.exp(-.5))
    check("each_nonlinear_or_arithmetic_primitive_outwardly_contains_point_evaluation", all(interval.lo <= value <= interval.hi for interval,value in zip(arithmetic_examples,exact_examples)))
    check("output_law_and_result_identities_are_canonical", all(output["output_interval_certificate_id"] == hashlib.sha256(canonical({key:value for key,value in output.items() if key != "output_interval_certificate_id"})).hexdigest() for law in certificates.values() for output in law["outputs"]) and all(law["law_interval_certificate_id"] == hashlib.sha256(canonical({key:value for key,value in law.items() if key != "law_interval_certificate_id"})).hexdigest() for law in certificates.values()) and result["interval_evaluation_receipt_id"] == hashlib.sha256(canonical({key:value for key,value in result.items() if key != "interval_evaluation_receipt_id"})).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm657-g3-") as temporary:
        directory = Path(temporary); output = directory / "nested/result.json"
        run = subprocess.run([sys.executable,str(ROOT/"build_physical_law_interval_evaluation.py"),"--gate2-evidence",str(GATE2),"--policy",str(POLICY),"--laws",str(LAWS),"--bindings",str(BINDINGS),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        reordered_laws = json.loads(LAWS.read_text()); reordered_laws["laws"].reverse()
        for law in reordered_laws["laws"]: law["nodes"].reverse()
        reordered_law_path = directory/"reordered-laws.json"; reordered_law_path.write_bytes(canonical(reordered_laws))
        reordered_bindings = json.loads(BINDINGS.read_text()); reordered_bindings = {key:reordered_bindings[key] for key in reversed(list(reordered_bindings))}
        reordered_binding_path = directory/"reordered-bindings.json"; reordered_binding_path.write_bytes(canonical(reordered_bindings))
        reordered = build(laws=reordered_law_path, bindings=reordered_binding_path, frozen=False)
        check("zero_code_cli_storage_order_and_repeated_runs_are_deterministic", run.returncode == 0 and cli.get("interval_evaluation_receipt_id") == result["interval_evaluation_receipt_id"] == build()["interval_evaluation_receipt_id"] == reordered["interval_evaluation_receipt_id"] and before == {path:hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        primitive_attacks = []
        operations = (
            lambda: I(-1.,1.).reciprocal(), lambda: I(-1.,1.).sqrt(), lambda: I(0.,1.).log(),
            lambda: I(1000.,1001.).exp(), lambda: I(0.,0.).power(-1),
            lambda: _eval_operator("clamp",[(I(0.,1.),),(I(2.,3.),),(I(1.,1.5),)]),
            lambda: I(float("nan"),1.),
        )
        for operation in operations:
            try: operation(); primitive_attacks.append(False)
            except (PhysicalLawIntervalError, ValueError, OverflowError): primitive_attacks.append(True)
        check("zero_divisor_negative_sqrt_nonpositive_log_overflow_power_clamp_and_nonfinite_domains_fail_closed", all(primitive_attacks))
        base_bindings = json.loads(BINDINGS.read_text()); attacked = copy.deepcopy(base_bindings); attacked["time_derivative_intervals"].clear(); path = directory/"missing-derivative.json"; path.write_bytes(canonical(attacked))
        refused = []
        try: build(bindings=path,frozen=False); refused.append(False)
        except (PhysicalLawIntervalError, KeyError, TypeError): refused.append(True)
        attacked = copy.deepcopy(base_bindings); attacked["parameter_intervals"]["variance"]=[-.1,.1]; path=directory/"zero-variance.json"; path.write_bytes(canonical(attacked))
        try: build(bindings=path,frozen=False); refused.append(False)
        except (PhysicalLawIntervalError, KeyError, TypeError): refused.append(True)
        attacked_policy=json.loads(POLICY.read_text()); attacked_policy["resource_bounds"]["maximum_scalar_intervals"]=2; path=directory/"resource-policy.json"; path.write_bytes(canonical(attacked_policy))
        try: build(policy=path,frozen=False); refused.append(False)
        except (PhysicalLawIntervalError, KeyError, TypeError): refused.append(True)
        bad_gate2=json.loads(GATE2.read_text());bad_gate2["evidence_identity"]="0"*64;path=directory/"bad-gate2.json";path.write_bytes(canonical(bad_gate2))
        try: build(gate2=path,frozen=False); refused.append(False)
        except (PhysicalLawIntervalError, KeyError, TypeError): refused.append(True)
        check("missing_derivative_singular_binding_resource_and_lineage_attacks_fail_closed", all(refused))
    check("evaluation_performs_no_differentiation_emission_training_or_physical_authority", result["outward_rounded_interval_evaluation_executed"] and result["domain_proof_executed"] and not any(result[key] for key in ("symbolic_differentiation_executed","certified_operator_emitted","proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
    passed=sum(item["passed"] for item in checks)
    evidence={"schema":"worldmodel.round657.interval-evaluation-evidence.v1","round":657,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_657_gate2_evidence_identity":result["round_657_gate2_evidence_identity"],"round_657_gate2_receipt_id":result["round_657_gate2_receipt_id"],"interval_evaluation_receipt_id":result["interval_evaluation_receipt_id"],"counts":result["counts"],"outward_rounded_interval_evaluation_executed":True,"domain_proof_executed":True,"symbolic_differentiation_executed":False,"certified_operator_emitted":False,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-657-interval-evaluation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks)==16,len(checks);assert passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0


if __name__ == "__main__": raise SystemExit(main())
