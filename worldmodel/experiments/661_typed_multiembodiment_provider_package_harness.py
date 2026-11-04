from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));PACKAGE=ROOT/"build/round661-provider";CERT=ROOT/"data/round-661-typed-multiembodiment-provider-package-certificate.json";BUNDLE=ROOT/"data/round-661-shared-typed-transition-tensors"
from src.variable_scene_reasoning_contract import canonical

def refused(function):
    try:function();return False
    except (ValueError,OSError,KeyError,RuntimeError):return True

def main()->int:
    sys.path.insert(0,str(PACKAGE));from provider import TypedMultiEmbodimentProvider
    certificate=json.loads(CERT.read_text(encoding="utf-8"));manifest=json.loads((PACKAGE/"manifest.json").read_text(encoding="utf-8"));checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    unsigned=dict(certificate);receipt=unsigned.pop("provider_package_receipt_id",None);check("package_certificate_is_content_addressed_and_binds_gate8",receipt==hashlib.sha256(canonical(unsigned)).hexdigest() and certificate["gate8_evidence_identity"]=="a9dd6a4cd050d87f63a513c4d64d8440169c2c3bee5571f4d5904f3dd7128b1d")
    m=dict(manifest);provider_receipt=m.pop("provider_receipt_id",None);check("manifest_is_content_addressed",provider_receipt==hashlib.sha256(canonical(m)).hexdigest()==certificate["provider_receipt_id"])
    check("package_is_small_complete_and_nonvisual",certificate["file_count"]==5 and certificate["package_bytes"]==sum(p.stat().st_size for p in PACKAGE.iterdir() if p.is_file())==160216<1_000_000 and not certificate["visual_processing_included"])
    check("all_manifest_artifacts_are_byte_exact",all((PACKAGE/row["file"]).is_file() and hashlib.sha256((PACKAGE/row["file"]).read_bytes()).hexdigest()==row["sha256"] and (PACKAGE/row["file"]).stat().st_size==row["bytes"] for row in manifest["artifacts"].values()))
    check("source_and_adapted_checkpoint_lineage_is_exact",manifest["artifacts"]["aloha_checkpoint"]["sha256"]=="60d90d0ca4afbacb7dbd95bd42564fe213bdcb5d3d4713638f43ed453947b529" and manifest["artifacts"]["droid_checkpoint"]["sha256"]=="5c78b60fd9984e423bdbf1f025832496239fd003408c909ab0d7d1c15ab234b2")
    check("two_distinct_typed_embodiment_adapters_are_declared",set(manifest["embodiments"])=={"aloha_sim_joint","droid_real_franka_cartesian"} and manifest["embodiments"]["aloha_sim_joint"]["state_dimension"]==manifest["embodiments"]["aloha_sim_joint"]["action_dimension"]==14 and manifest["embodiments"]["droid_real_franka_cartesian"]["state_dimension"]==manifest["embodiments"]["droid_real_franka_cartesian"]["action_dimension"]==7)
    provider=TypedMultiEmbodimentProvider(PACKAGE);aloha=np.load(BUNDLE/"aloha-source-train-input-values.npy",allow_pickle=False)[0];droid=np.load(BUNDLE/"droid-target-train-input-values.npy",allow_pickle=False)[0]
    ar={"schema":"worldmodel.typed-dynamics-request.v1","embodiment":"aloha_sim_joint","state":aloha[:14].tolist(),"action":aloha[14:28].tolist()};dr={"schema":"worldmodel.typed-dynamics-request.v1","embodiment":"droid_real_franka_cartesian","state":droid[:7].tolist(),"action":droid[14:21].tolist()};ao=provider.predict(ar);do=provider.predict(dr)
    check("both_typed_adapters_execute_finite_dimensioned_inference",len(ao["residual"])==14 and all(math.isfinite(x) for x in ao["residual"]) and ao["state_semantics"]=="publisher_native_named_motor_coordinates" and len(do["residual"])==7 and all(math.isfinite(x) for x in do["residual"]) and do["state_semantics"]=="base_frame_eef_xyz_euler_plus_observed_gripper")
    check("runtime_is_deterministic",ao==provider.predict(ar) and do==provider.predict(dr))
    check("rejected_evaluation_and_negative_transfer_are_not_hidden",manifest["status"]==certificate["status"]=="research_candidate_heldout_rejected_proposal_only" and not manifest["heldout_summary"]["heldout_accepted"] and manifest["heldout_summary"]["negative_transfer_detected"] and do["evaluation_status"]=="heldout_rejected_negative_transfer_vs_target_specialist")
    check("uncertainty_boundaries_are_explicit_and_nonformal",ao["uncertainty"]["status"]=="unavailable_for_this_adapter" and not ao["uncertainty"]["formal_coverage_claim"] and do["uncertainty"]["status"]=="diagnostic_reference_only" and not do["uncertainty"]["formal_coverage_claim"])
    check("outputs_are_proposal_only_and_nondispatching",all(row["proposal_only"] and not row["dispatch_authorized"] and not row["physical_execution_authorized"] and "action" not in row for row in (ao,do)))
    check("unsupported_malformed_or_nonfinite_requests_fail_closed",refused(lambda:provider.predict({**dr,"embodiment":"unknown"})) and refused(lambda:provider.predict({**dr,"state":[0.0]})) and refused(lambda:provider.predict({**dr,"state":[float("nan")]*7})))
    with tempfile.TemporaryDirectory(prefix="wm661-g9-") as tmp:
        copied=Path(tmp)/"package";shutil.copytree(PACKAGE,copied);path=copied/"droid-adapted-shared.safetensors";path.write_bytes(path.read_bytes()+b"tamper");check("artifact_tampering_fails_closed",refused(lambda:TypedMultiEmbodimentProvider(copied)))
    check("raw_targets_and_visual_assets_are_absent",not any("target-residual" in p.name or p.suffix.lower() in {".mp4",".png",".jpg",".jpeg"} for p in PACKAGE.iterdir()) and not certificate["raw_target_artifacts_included"])
    with tempfile.TemporaryDirectory(prefix="wm661-g9-cli-") as tmp:
        request=Path(tmp)/"request.json";request.write_bytes(canonical(dr));run=subprocess.run([sys.executable,str(ROOT/"run_typed_multiembodiment_provider.py"),str(request)],cwd=ROOT,capture_output=True,text=True,timeout=30);output=json.loads(run.stdout) if run.returncode==0 else {};check("zero_code_cli_reproduces_provider_inference",run.returncode==0 and output==do)
    check("claim_and_authority_boundary_remains_closed",not manifest["claim_boundary"]["visual_processing"] and not manifest["claim_boundary"]["object_state"] and not manifest["claim_boundary"]["contact_state"] and not manifest["claim_boundary"]["live_control_evaluated"] and not certificate["hardware_dispatch_performed"] and not certificate["deployment_approved"] and not certificate["physical_execution_authorized"])
    passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round661.typed-multiembodiment-provider-package-evidence.v1","round":661,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate8_evidence_identity":certificate["gate8_evidence_identity"],"provider_package_receipt_id":receipt,"provider_receipt_id":provider_receipt,"package_bytes":certificate["package_bytes"],"embodiments":certificate["embodiments"],"heldout_accepted":False,"negative_transfer_detected":True,"proposal_only":True,"formal_adapted_coverage_claim":False,"raw_target_artifacts_included":False,"visual_processing_included":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-661-typed-multiembodiment-provider-package-evidence.json").write_bytes(canonical(evidence));assert len(checks)==16;assert passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
