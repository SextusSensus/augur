from __future__ import annotations

import json
from pathlib import Path

from src.round678_protected_comparison_custody import canonical_id, sha256
from src.round678_research_to_product_state import classify


ROOT=Path(__file__).resolve().parent; PROGRESS=ROOT/"data/round678-progress.json"; RUNBOOK=ROOT/"specs/round678_end_to_end_operator_runbook.json"; MACHINE=ROOT/"specs/round678_research_to_product_state_machine.json"; OUT=ROOT/"build-round678-comparison/research-to-product-operator-state.json"


def current_state(progress:dict)->dict:
    return {"schema":"worldmodel.round678.operator-state-input.v1","round":678,"training_authorization_verified":bool(progress.get("real_training_authorization_created",False)),"training_authorization_draft_ready":bool(progress.get("training_authorization_draft_package_present",False)),"verified_training_run_count":int(progress.get("training_run_output_count",0)),"training_completion_verified":bool(progress.get("real_training_completion_verified",False)),"collection_authorization_verified":bool(progress.get("real_fresh_collection_authorization_created",False)),"fresh_episode_count":int(progress.get("real_round678_source_episode_count",0)),"fresh_input_custody_verified":bool(progress.get("real_fresh_input_custody_verified",False)),"choice_authorization_verified":bool(progress.get("real_choice_authorization_created",False)),"frozen_choice_count":int(progress.get("real_round678_choice_freeze_count",0))*360,"protected_open_authorization_verified":bool(progress.get("real_protected_open_authorization_created",False)),"protected_outcome_open_count":int(progress.get("protected_outcome_open_count",0)),"protected_result_verified":bool(progress.get("real_round678_protected_result_verified",False)),"external_target_declared":bool(progress.get("real_external_target_declared",False)),"external_hil_handoff_verified":bool(progress.get("real_round678_external_hil_handoff_created",False)),"external_evidence_accepted":bool(progress.get("real_external_hil_evidence_accepted",False)),"independent_safety_timing_accepted":bool(progress.get("real_independent_safety_timing_accepted",False)),"deployment_acceptance_passed":bool(progress.get("deployment_approved",False)),"hardware_dispatch_count":int(progress.get("hardware_dispatch_count",0)),"physical_execution_authorized":bool(progress.get("physical_execution_authority",False))}


def commands(runbook:dict)->dict[str,str]:
    stages={row["id"]:row for row in runbook["stages"]}
    training=stages["authorize_and_train_four_baselines"]; collection=stages["reserve_and_collect_fresh_simulator_campaign"]; choice=stages["authorize_and_freeze_four_system_choices"]; opened=stages["authorize_open_evaluate_and_verify_once"]; hil=stages["external_robot_or_exact_controller_hil"]
    return {"prepare_and_verify_training_authorization":training["authorization_draft_command"],"independent_operator_review_and_issue_training_authorization":"review build-round678-operator-handoff/README.md, then an independent operator issues, verifies, and stages a true package","execute_remaining_training_runs":"run the remaining commands listed in stage authorize_and_train_four_baselines after explicit authorization","verify_training_completion":stages["independently_verify_training_completion"]["command"],"prepare_and_verify_collection_authorization":collection["authorization_draft_command"],"collect_fresh_simulator_campaign":collection["collector_command"],"verify_fresh_input_custody":"validate the new fresh-input manifest with src/round678_protected_comparison_custody.py","prepare_and_verify_choice_authorization":choice["authorization_draft_command"],"execute_and_freeze_choices":choice["command"],"prepare_custody_and_verify_open_authorization":opened["custodian_commitment_command"],"open_evaluate_and_verify_once":opened["command"],"verify_protected_result":"inspect protected-comparison-result-verification.json and require passed=true","complete_external_target_declaration":f"complete {hil['target_declaration_template']} with an external partner","prepare_external_hil_handoff":hil["handoff_command"],"execute_external_shadow_or_exact_hil_campaign":hil["campaign_operator"],"accept_independent_safety_and_timing_evidence":"complete the independent Round 670 safety, clock, fault-injection, and auditor gates","run_deployment_acceptance_gate":"run deployment acceptance only after authentic external and independent-safety evidence"}


def main()->None:
    progress=json.loads(PROGRESS.read_text(encoding="utf-8")); runbook=json.loads(RUNBOOK.read_text(encoding="utf-8")); state=current_state(progress); classification=classify(state,commands(runbook)); report={"schema":"worldmodel.round678.research-to-product-operator-state.v1","round":678,"state_source":"audited_progress_ledger","progress_ledger_sha256":sha256(PROGRESS),"runbook_sha256":sha256(RUNBOOK),"state_machine_sha256":sha256(MACHINE),"state":state,**classification,"progress_percent":progress["current_progress_percent"],"percentage_awarded":0.0,"claim_boundary":"Read-only state inspection and next-action routing; no authorization, execution, evidence acceptance, or progress credit."}; report["report_id"]=canonical_id(report); OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8"); print(json.dumps(report,indent=2))


if __name__=="__main__": main()
