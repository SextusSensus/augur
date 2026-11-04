from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round683_aggregated_features import new_raw_features
from src.round680_decision_features import FEATURE_GROUPS,feature_slices
from src.round680_decision_head import canonical_id,sha256


def main()->None:
 root=Path(__file__).resolve().parent;old=root/"data/round686-regret-sensitive-features";new=root/"data/round720-on-policy-contact-corpus";om=json.loads((old/"manifest.json").read_text());nm=json.loads((new/"manifest.json").read_text());nv=json.loads((new/"verification.json").read_text())
 if nv.get("status")!="passed" or not nv.get("round721_training_authorized") or nm.get("tensor_sha256")!=sha256(new/"counterfactuals.npz"):raise SystemExit("Round720 corpus not verified")
 with np.load(old/"features.npz",allow_pickle=False) as source:o={k:source[k].copy() for k in source.files}
 with np.load(new/"counterfactuals.npz",allow_pickle=False) as source:n={k:source[k].copy() for k in source.files}
 old_peg=o["task_index"]==2;new_raw=new_raw_features(root,n);raw=np.concatenate([o["raw_features"][old_peg],new_raw]);utilities=np.concatenate([o["utility_target"][old_peg],n["candidate_utilities"]]).astype(np.float32);successes=np.concatenate([o["success_target"][old_peg],n["candidate_successes"]]).astype(np.bool_);roles=np.full(864,"train",dtype="U32");source_round=np.concatenate([o["source_round"][old_peg],np.full(384,720,dtype=np.int64)]);width=sum(FEATURE_GROUPS.values());fit=raw.reshape(-1,width).astype(np.float64);mean,scale=fit.mean(0),fit.std(0);constant=scale<1e-8;scale[constant]=1;normalized=((raw.astype(np.float64)-mean)/scale).astype(np.float32)
 if raw.shape!=(864,8,477) or not np.isfinite(raw).all():raise SystemExit("Round721 feature inventory differs")
 arrays={"raw_features":raw,"normalized_features":normalized,"feature_mean":mean,"feature_scale":scale,"constant_feature_mask":constant,"utility_target":utilities,"success_target":successes,"role":roles,"task_index":np.full(864,2,dtype=np.int64),"source_round":source_round};out=root/"data/round721-expanded-contact-features";out.mkdir(parents=True,exist_ok=True);tp=out/"features.npz";np.savez_compressed(tp,**arrays)
 m={"schema":"worldmodel.round721.expanded-contact-features.v1","round":721,"status":"training_features_complete_pending_independent_verification","state_count":864,"candidate_count":8,"feature_width":477,"contact_expert_input_width":227,"existing_round686_Peg_state_count":480,"new_round720_state_count":384,"training_state_count":864,"normalization_fit_candidate_rows":6912,"feature_groups":FEATURE_GROUPS,"feature_slices":feature_slices(),"old_feature_manifest_id":om["manifest_id"],"round720_source_manifest_id":nm["manifest_id"],"round720_verification_evidence_id":nv["evidence_id"],"rejected_development_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"preregistration_sha256":sha256(root/"specs/round721_expanded_contact_expert_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))


if __name__=="__main__":main()

