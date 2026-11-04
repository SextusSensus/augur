from __future__ import annotations
import hashlib,json,math,shutil,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));PACKAGE=ROOT/"build/round663-provider";CERT=ROOT/"data/round-663-xarm-proposal-provider-package-certificate.json";TENSORS=ROOT/"build/round663-tensors";OUTPUT=ROOT/"data/round-663-xarm-proposal-provider-package-evidence.json"
from src.variable_scene_reasoning_contract import canonical

def refused(function):
    try:function();return False
    except (ValueError,OSError,KeyError,RuntimeError,TypeError):return True

def main()->int:
    sys.path.insert(0,str(PACKAGE));from provider import XArmProposalProvider
    certificate=json.loads(CERT.read_text(encoding="utf-8"));manifest=json.loads((PACKAGE/"manifest.json").read_text(encoding="utf-8"));checks=[]
    def check(name,value):checks.append({"name":name,"passed":bool(value)})
    unsigned=dict(certificate);receipt=unsigned.pop("provider_package_receipt_id",None);check("package_certificate_is_content_addressed_and_binds_gate8",receipt==hashlib.sha256(canonical(unsigned)).hexdigest() and certificate["gate8_evidence_identity"]=="2483795776ed02f9329390b35ca2509ee8607173baf8bf8ccd325dd73d937240")
    m=dict(manifest);provider_receipt=m.pop("provider_receipt_id",None);check("manifest_is_content_addressed",provider_receipt==hashlib.sha256(canonical(m)).hexdigest()==certificate["provider_receipt_id"])
    check("package_is_small_complete_and_nonvisual",certificate["file_count"]==4 and certificate["package_bytes"]==sum(p.stat().st_size for p in PACKAGE.iterdir() if p.is_file())<250_000 and not certificate["visual_processing_included"])
    check("all_manifest_artifacts_are_byte_exact",all((PACKAGE/r["file"]).is_file() and hashlib.sha256((PACKAGE/r["file"]).read_bytes()).hexdigest()==r["sha256"] and (PACKAGE/r["file"]).stat().st_size==r["bytes"] for r in manifest["artifacts"].values()))
    check("adapted_checkpoint_lineage_is_exact",manifest["artifacts"]["checkpoint"]["sha256"]=="d53175267677518eaef92c5f964b14ad1b5e1a99ca4bc7239dc97096588dadd0")
    contract=manifest["embodiment"];check("single_typed_xarm_interface_is_exact",contract["id"]=="xarm_real_absolute_pose" and contract["state_dimension"]==6 and contract["action_dimension"]==7 and contract["response_delay_steps"]==3 and contract["sample_rate_hz"]==10)
    provider=XArmProposalProvider(PACKAGE);values=np.load(TENSORS/"xarm-target-train-input-values.npy",allow_pickle=False)[0];request={"schema":"worldmodel.xarm-dynamics-request.v1","embodiment_id":"xarm_real_absolute_pose","state":values[:6].tolist(),"action":values[14:21].tolist()};output=provider.predict(request)
    check("typed_provider_executes_finite_pose_inference",len(output["residual"])==len(output["predicted_pose"])==6 and all(math.isfinite(x) for x in output["residual"]+output["predicted_pose"]) and all(-math.pi<=x<math.pi for x in output["predicted_pose"][3:]))
    check("runtime_is_deterministic",output==provider.predict(request))
    summary=manifest["heldout_summary"];check("heldout_rejection_and_comparisons_are_honest",manifest["status"]=="research_candidate_heldout_rejected_proposal_only" and not summary["heldout_accepted"] and not summary["negative_transfer_detected"] and summary["adapted_normalized_rmse"]<summary["persistence_normalized_rmse"] and summary["adapted_normalized_rmse"]<summary["target_scratch_normalized_rmse"] and summary["adapted_normalized_rmse"]>summary["target_train_proportional_servo_normalized_rmse"] and summary["action_permuted_normalized_rmse"]>summary["adapted_normalized_rmse"] and summary["adapted_horizon5_normalized_rmse"]<summary["persistence_horizon5_normalized_rmse"])
    check("uncertainty_is_explicitly_diagnostic_not_formal",output["uncertainty"]["status"]=="diagnostic_reference_only" and output["uncertainty"]["normalized_radius"]==3.901501417160034 and not output["uncertainty"]["formal_coverage_claim"] and not certificate["formal_adapted_coverage_claim"])
    check("output_is_proposal_only_and_has_no_action_or_authority",output["proposal_only"] and not output["heldout_accepted"] and not output["dispatch_authorized"] and not output["deployment_authorized"] and not output["physical_execution_authorized"] and "action" not in output)
    malformed=[{**request,"embodiment_id":"unknown"},{**request,"state":[0.0]},{**request,"state":[float("nan")]*6},{**request,"action":request["action"][:6]+[-0.1]},{**request,"action":request["action"][:6]+[1.1]},{**request,"schema":"wrong"}];check("unsupported_malformed_nonfinite_and_gripper_requests_fail_closed",all(refused(lambda row=row:provider.predict(row)) for row in malformed))
    with tempfile.TemporaryDirectory(prefix="wm663-g9-") as tmp:
        copied=Path(tmp)/"package";shutil.copytree(PACKAGE,copied);path=copied/"xarm-adapted-shared.safetensors";path.write_bytes(path.read_bytes()+b"tamper");check("artifact_tampering_fails_closed",refused(lambda:XArmProposalProvider(copied)))
    check("raw_targets_visual_assets_and_dispatch_code_are_absent",not any("target-residual" in p.name or p.suffix.lower() in {".mp4",".png",".jpg",".jpeg"} for p in PACKAGE.iterdir()) and not certificate["raw_target_artifacts_included"] and not certificate["hardware_dispatch_performed"])
    with tempfile.TemporaryDirectory(prefix="wm663-g9-cli-") as tmp:
        path=Path(tmp)/"request.json";path.write_bytes(canonical(request));run=subprocess.run([sys.executable,str(ROOT/"run_xarm_proposal_provider.py"),str(path)],cwd=ROOT,capture_output=True,text=True,timeout=30);cli=json.loads(run.stdout) if run.returncode==0 else {};check("zero_code_cli_reproduces_provider_inference",run.returncode==0 and cli==output)
    boundary=manifest["claim_boundary"];check("claim_and_authority_boundary_remains_closed",not boundary["visual_processing"] and not boundary["object_state"] and not boundary["contact_state"] and not boundary["live_control_evaluated"] and not boundary["dispatch_authorized"] and not boundary["deployment_authorized"] and not boundary["physical_execution_authorized"] and not certificate["deployment_approved"])
    passed=sum(row["passed"] for row in checks);evidence={"schema":"worldmodel.round663.xarm-proposal-provider-package-evidence.v1","round":663,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate8_evidence_identity":certificate["gate8_evidence_identity"],"provider_receipt_id":certificate["provider_receipt_id"],"provider_package_receipt_id":certificate["provider_package_receipt_id"],"heldout_accepted":False,"negative_transfer_detected":False,"proposal_only":True,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();content=canonical(evidence)
    if OUTPUT.exists() and OUTPUT.read_bytes()!=content:raise ValueError("existing Gate 9 evidence differs")
    OUTPUT.write_bytes(content);print(json.dumps(evidence,indent=2));return 0 if passed==16 else 1
if __name__=="__main__":raise SystemExit(main())
