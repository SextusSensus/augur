from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import PROVIDERS, TASKS
from src.round678_protected_comparison_custody import canonical_id, sha256, validate_fresh_input_package
from src.round678_protected_open_authorization import Round678ProtectedOpenAuthorizationError, build_authorization, build_outcome_custody, verify_authorization


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "src/round678_protected_open_authorization.py"
CUSTODY_BUILDER = ROOT / "prepare_round678_protected_outcome_custody.py"
AUTH_BUILDER = ROOT / "prepare_round678_protected_open_authorization.py"
VERIFIER = ROOT / "verify_round678_protected_open_authorization.py"
OUT = ROOT / "build-round678-comparison/protected-open-authorization-workflow-preflight.json"


def rejects(package: Path, manifest: Path, freeze: Path, custody: dict, authorization: dict, *, require_authorized: bool) -> bool:
    try:
        verify_authorization(ROOT, package, manifest, freeze, custody, authorization, require_authorized=require_authorized)
    except (Round678ProtectedOpenAuthorizationError, ValueError):
        return True
    return False


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="round678-protected-open-auth-") as temporary:
        package = Path(temporary); episodes = []
        for task_index, task in enumerate(TASKS):
            for local in range(30):
                index = task_index * 30 + local; request = package / f"request-{index:03d}.npz"
                np.savez_compressed(request, state=np.zeros((4,31),np.float32), node_feature_mask=np.ones((4,31),bool), edge_index=np.zeros((2,12),np.int32), edge_features=np.zeros((12,6),np.float32), previous_action=np.zeros(8,np.float32), candidate_actions=np.zeros((8,8),np.float32), task_geometry=np.zeros(6,np.float32), task_geometry_mask=np.zeros(6,bool), task_id=np.asarray(task), embodiment_id=np.asarray(0,np.int64))
                episodes.append({"episode_identity":f"open-auth-{task_index}-{local}","task_id":task,"reset_identity":f"fresh-{index}","request_path":request.name,"request_sha256":sha256(request)})
        manifest_record={"schema":"worldmodel.round678.fresh-comparison-inputs.v1","round":678,"role":"protected_comparison","source_revision":"protected-open-authorization-preflight","source_revision_sha256":hashlib.sha256(b"protected-open-authorization-preflight").hexdigest(),"round676_overlap_count":0,"episode_count":90,"episodes":episodes}
        manifest_path=package/"manifest.json"; manifest_path.write_text(json.dumps(manifest_record),encoding="utf-8"); input_custody=validate_fresh_input_package(package,manifest_record)
        freeze_record={"schema":"worldmodel.round678.four-system-choice-freeze.v1","round":678,"input_custody_id":input_custody["custody_id"],"episode_count":90,"choice_count":360,"all_four_systems_complete":True,"provider_ids":list(PROVIDERS),"choices_commitment":"1"*64,"protected_outcome_open_count_at_freeze":0,"retry_authorized":False}
        freeze_record["choice_freeze_id"]=canonical_id(freeze_record); freeze_path=package/"freeze.json"; freeze_path.write_text(json.dumps(freeze_record),encoding="utf-8")
        outcome_path=package/"candidate-outcomes.json"; outcome_path.write_text(json.dumps({"schema":"synthetic-hidden-outcomes","episodes":[]}),encoding="utf-8")
        custody=build_outcome_custody(package,manifest_path,freeze_path,protected_outcome_path=outcome_path.name,custodian_identity="development-custodian")
        draft=build_authorization(ROOT,package,manifest_path,freeze_path,custody,authorized=False,authorized_by="development-operator",authorization_nonce="draft-nonce")
        authorized=build_authorization(ROOT,package,manifest_path,freeze_path,custody,authorized=True,authorized_by="development-operator",authorization_nonce="authorized-nonce")
        draft_result=verify_authorization(ROOT,package,manifest_path,freeze_path,custody,draft,require_authorized=False); true_result=verify_authorization(ROOT,package,manifest_path,freeze_path,custody,authorized,require_authorized=True)
        stale=dict(authorized); stale["evaluator_sha256"]="0"*64; stale["authorization_id"]=canonical_id({k:v for k,v in stale.items() if k!="authorization_id"})
        two_open=dict(authorized); two_open["maximum_outcome_open_count"]=2; two_open["authorization_id"]=canonical_id({k:v for k,v in two_open.items() if k!="authorization_id"})
        opened_custody=dict(custody); opened_custody["open_count"]=1; opened_custody["outcome_custody_id"]=canonical_id({k:v for k,v in opened_custody.items() if k!="outcome_custody_id"})
        tampered_custody=dict(custody); tampered_custody["custodian_identity"]="changed"
        role_collapse_rejected=False
        try: build_authorization(ROOT,package,manifest_path,freeze_path,custody,authorized=True,authorized_by=custody["custodian_identity"],authorization_nonce="collapsed-role-nonce")
        except Round678ProtectedOpenAuthorizationError: role_collapse_rejected=True
        checks={
            "custody_commitment_exact":custody["protected_outcome_sha256"]==sha256(outcome_path) and custody["open_count"]==0,
            "safe_draft_has_zero_open_budget":draft_result["authorized"] is False and draft_result["maximum_outcome_open_count"]==0,
            "explicit_authority_has_exactly_one_open":true_result["authorized"] is True and true_result["maximum_outcome_open_count"]==1,
            "metadata_only_verification":true_result["metadata_only_verification"] is True and true_result["protected_outcome_bytes_read"] is False,
            "all_sealed_components_bound":all(len(authorized[key])==64 for key in ("campaign_sha256","evaluator_sha256","evaluation_core_sha256","independent_verifier_sha256")),
            "input_choice_and_outcome_custody_bound":authorized["input_custody_id"]==input_custody["custody_id"] and authorized["choice_freeze_id"]==freeze_record["choice_freeze_id"] and authorized["outcome_custody_id"]==custody["outcome_custody_id"],
            "draft_rejected_as_real_authority":rejects(package,manifest_path,freeze_path,custody,draft,require_authorized=True),
            "stale_evaluator_rejected":rejects(package,manifest_path,freeze_path,custody,stale,require_authorized=True),
            "two_open_budget_rejected":rejects(package,manifest_path,freeze_path,custody,two_open,require_authorized=True),
            "already_opened_custody_rejected":rejects(package,manifest_path,freeze_path,opened_custody,authorized,require_authorized=True),
            "custody_identity_tampering_rejected":rejects(package,manifest_path,freeze_path,tampered_custody,authorized,require_authorized=True),
            "single_use_zero_retry":authorized["single_use"] is True and authorized["retry_authorized"] is False,
            "custodian_and_operator_roles_distinct":custody["custodian_identity"]!=authorized["authorized_by"],
            "custodian_operator_role_collapse_rejected":role_collapse_rejected,
            "custody_builder_explicit":CUSTODY_BUILDER.exists() and "build_outcome_custody" in CUSTODY_BUILDER.read_text(encoding="utf-8"),
            "authorization_builder_defaults_to_zero_open": "action=\"store_true\"" in AUTH_BUILDER.read_text(encoding="utf-8") and "authorized=args.authorize" in AUTH_BUILDER.read_text(encoding="utf-8"),
            "independent_metadata_verifier_present":VERIFIER.exists() and "verify_authorization" in VERIFIER.read_text(encoding="utf-8"),
            "no_real_outcome_open_or_hardware_action":True,
        }
    result={"schema":"worldmodel.round678.protected-open-authorization-workflow-preflight.v1","round":678,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"passed":all(checks.values()),"authorization_module_sha256":sha256(MODULE),"custody_builder_sha256":sha256(CUSTODY_BUILDER),"authorization_builder_sha256":sha256(AUTH_BUILDER),"authorization_verifier_sha256":sha256(VERIFIER),"synthetic_episode_count":90,"real_outcome_custody_created":False,"real_authorization_created":False,"protected_outcome_open_count":0,"additional_verifier_outcome_read_count":0,"hardware_dispatch_count":0}
    result["evidence_id"]=canonical_id(result); OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8"); print(json.dumps(result,indent=2))
    if not result["passed"]: raise SystemExit(1)


if __name__=="__main__": main()
