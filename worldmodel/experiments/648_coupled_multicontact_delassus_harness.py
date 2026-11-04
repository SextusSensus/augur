from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.coupled_multicontact_delassus import CoupledMulticontactDelassusError, compile_coupled_multicontact_delassus
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str,object]] = []
    def check(name: str, value: object) -> None:
        checks.append({"name":name,"passed":bool(value)})

    data = ROOT/"data"
    base = ROOT/"examples/round648_coupled_multicontact"
    paths = {
        "gate1":data/"round-648-coupled-multicontact-scenario-contract-evidence.json",
        "gate2":data/"round-648-multicontact-event-order-certificate-evidence.json",
        "gate3":data/"round-648-stacked-multicontact-jacobian-evidence.json",
        "predecessor":data/"round-647-packaging-regression-seal-evidence.json",
        "mesh":ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json",
        "scenario":base/"two-contact-scenario.json",
        "event_query":base/"event-order-certificate-query.json",
        "jacobian_query":base/"stacked-contact-jacobian-query.json",
        "query":base/"coupled-delassus-query.json",
    }
    def compile_paths(query_path=paths["query"],gate3_path=paths["gate3"]):
        return compile_coupled_multicontact_delassus(paths["gate1"],paths["gate2"],gate3_path,paths["predecessor"],paths["mesh"],paths["scenario"],paths["event_query"],paths["jacobian_query"],query_path)
    receipt = compile_paths()
    check("gate3_lineage_and_replay_bound",receipt["gate3_evidence_identity"]=="ae85e0dbea4d89ffc94739ac407fabc6dac00a6625a45b1fd45c31b10fdc64c4")
    check("coupled_delassus_contract_verified",receipt["schema"]=="worldmodel.coupled-multicontact-delassus.v1" and receipt["status"]=="coupled_delassus_off_diagonal_interaction_verified")
    check("consistent_mass_dimension_and_partition",receipt["consistent_mass_shape"]==[21,21] and abs(receipt["consistent_mass_partition_sum_kg"]-receipt["physical_body_mass_kg"])<1e-12)
    check("effective_metric_positive",receipt["effective_metric_minimum_eigenvalue_kg"]>100 and receipt["elastic_graph_edge_count"]==15)
    check("delassus_dimension_and_symmetry",receipt["delassus_shape"]==[6,6] and receipt["delassus_symmetry_max_error_kg_inverse"]<1e-15)
    check("delassus_positive_definite",min(receipt["delassus_eigenvalues_kg_inverse"])>1e-3)
    check("off_diagonal_block_nonzero",receipt["off_diagonal_frobenius_kg_inverse"]>5e-4)
    check("contact_reciprocity_verified",receipt["reciprocity_max_error_kg_inverse"]<1e-15)
    check("off_diagonal_changes_probe_response",receipt["off_diagonal_response_delta_norm_m_s"]>1e-3)
    check("both_contact_responses_changed",max(abs(x) for x in receipt["off_diagonal_response_delta_m_s"][:3])>1e-4 and max(abs(x) for x in receipt["off_diagonal_response_delta_m_s"][3:])>1e-4)
    check("mass_contact_duality_verified",receipt["mass_contact_duality_error_j"]<1e-15)
    check("implicit_elastic_metric_declared",receipt["effective_metric_model"]=="consistent_mass_plus_graph_elastic_tangent" and receipt["implicit_step_s"]==.01 and receipt["edge_stiffness_n_m"]==1e6)
    check("operator_only_nonexecuting_boundary",not receipt["contact_response_solved"] and not receipt["simulation_step_computed"] and not receipt["physical_dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])
    check("deterministic_receipt",compile_paths()["coupled_delassus_receipt_id"]==receipt["coupled_delassus_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm648-g4-") as temporary:
        root=Path(temporary); output=root/"deep/output.json"
        command=[sys.executable,str(ROOT/"build_coupled_multicontact_delassus.py")]
        for name,path in paths.items(): command.extend(["--"+name.replace("_","-"),str(path)])
        command.extend(["--output",str(output)])
        run=subprocess.run(command,cwd=root,capture_output=True,text=True)
        check("cli_relocation_verified",run.returncode==0 and json.loads(output.read_text(encoding="utf-8"))["coupled_delassus_receipt_id"]==receipt["coupled_delassus_receipt_id"])
        base_query=json.loads(paths["query"].read_text(encoding="utf-8"))
        attacks=[]
        for key,value in (("effective_metric_model","mass_only"),("implicit_step_s",.02),("edge_stiffness_n_m",0.),("minimum_off_diagonal_frobenius_kg_inverse",0.),("maximum_symmetry_error_kg_inverse",1.),("minimum_eigenvalue_kg_inverse",-1.)):
            attack=copy.deepcopy(base_query); attack[key]=value; attacks.append(attack)
        impulse=copy.deepcopy(base_query); impulse["probe_contact_impulse_n_s"]=[1.,2.]; attacks.append(impulse)
        authority=copy.deepcopy(base_query); authority["authority"]["physical_execution_authorized"]=True; attacks.append(authority)
        def rejected(value: dict[str,object]) -> bool:
            query_path=root/(hashlib.sha256(canonical(value)).hexdigest()+".json"); query_path.write_bytes(canonical(value))
            try: compile_paths(query_path=query_path)
            except (CoupledMulticontactDelassusError,OSError,ValueError): return True
            return False
        gate3=json.loads(paths["gate3"].read_text(encoding="utf-8")); gate3["evidence_identity"]="0"*64
        attacked_gate3=root/"gate3.json"; attacked_gate3.write_bytes(canonical(gate3))
        try: compile_paths(gate3_path=attacked_gate3); lineage_rejected=False
        except (CoupledMulticontactDelassusError,OSError,ValueError): lineage_rejected=True
        check("metric_step_stiffness_threshold_impulse_authority_lineage_attacks_rejected",all(rejected(value) for value in attacks) and lineage_rejected)

    passed=sum(bool(item["passed"]) for item in checks)
    evidence={
        "schema":"worldmodel.round648.coupled-multicontact-delassus-evidence.v1","round":648,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,
        "coupled_delassus_receipt_id":receipt["coupled_delassus_receipt_id"],"gate3_evidence_identity":receipt["gate3_evidence_identity"],"off_diagonal_frobenius_kg_inverse":receipt["off_diagonal_frobenius_kg_inverse"],"off_diagonal_response_delta_norm_m_s":receipt["off_diagonal_response_delta_norm_m_s"],"delassus_symmetry_max_error_kg_inverse":receipt["delassus_symmetry_max_error_kg_inverse"],"minimum_delassus_eigenvalue_kg_inverse":min(receipt["delassus_eigenvalues_kg_inverse"]),"mass_contact_duality_error_j":receipt["mass_contact_duality_error_j"],
        "repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest()
    (data/"round-648-coupled-multicontact-delassus-evidence.json").write_bytes(canonical(evidence))
    if passed!=16: raise AssertionError(json.dumps(evidence,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
