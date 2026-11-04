from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round683_aggregated_features import new_raw_features
from src.round680_decision_features import FEATURE_GROUPS,feature_slices
from src.round680_decision_head import canonical_id,sha256


def main()->None:
 root=Path(__file__).resolve().parent;old=root/"data/round721-expanded-contact-features";new=root/"data/round725-multidomain-contact-corpus";om=json.loads((old/"manifest.json").read_text());nm=json.loads((new/"manifest.json").read_text());nv=json.loads((new/"verification.json").read_text())
 if nv.get("status")!="passed" or not nv.get("leave_domain_out_training_authorized") or nm.get("tensor_sha256")!=sha256(new/"counterfactuals.npz"):raise SystemExit("Round725 corpus not verified")
 with np.load(old/"features.npz",allow_pickle=False) as source:o={k:source[k].copy() for k in source.files}
 with np.load(new/"counterfactuals.npz",allow_pickle=False) as source:n={k:source[k].copy() for k in source.files}
 raw=np.concatenate([o["raw_features"],new_raw_features(root,n)]);utilities=np.concatenate([o["utility_target"],n["candidate_utilities"]]).astype(np.float32);successes=np.concatenate([o["success_target"],n["candidate_successes"]]).astype(np.bool_);roles=np.full(1440,"train",dtype="U32");domain_id=np.concatenate([np.full(864,-1,dtype=np.int64),n["domain_id"].astype(np.int64)]);source_round=np.concatenate([o["source_round"],np.full(576,725,dtype=np.int64)]);width=sum(FEATURE_GROUPS.values());fit=raw.reshape(-1,width).astype(np.float64);mean,scale=fit.mean(0),fit.std(0);constant=scale<1e-8;scale[constant]=1;normalized=((raw.astype(np.float64)-mean)/scale).astype(np.float32)
 if raw.shape!=(1440,8,477) or not np.isfinite(raw).all():raise SystemExit("Round725 feature inventory differs")
 arrays={"raw_features":raw,"normalized_features":normalized,"feature_mean":mean,"feature_scale":scale,"constant_feature_mask":constant,"utility_target":utilities,"success_target":successes,"role":roles,"task_index":np.full(1440,2,dtype=np.int64),"source_round":source_round,"domain_id":domain_id};out=root/"data/round725-multidomain-contact-features";out.mkdir(parents=True,exist_ok=True);tp=out/"features.npz";np.savez_compressed(tp,**arrays)
 m={"schema":"worldmodel.round725.multidomain-contact-features.v1","round":725,"status":"training_features_complete_pending_independent_verification","state_count":1440,"candidate_count":8,"feature_width":477,"contact_expert_input_width":227,"existing_state_count":864,"new_state_count":576,"new_states_per_domain":192,"normalization_fit_candidate_rows":11520,"feature_groups":FEATURE_GROUPS,"feature_slices":feature_slices(),"old_feature_manifest_id":om["manifest_id"],"round725_source_manifest_id":nm["manifest_id"],"round725_verification_evidence_id":nv["evidence_id"],"rejected_development_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"preregistration_sha256":sha256(root/"specs/round725_multidomain_contact_generalization_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))


if __name__=="__main__":main()
