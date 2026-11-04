from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256
def main()->None:
 root=Path(__file__).resolve().parent;arrays=[];bindings=[]
 for domain in range(6):
  d=root/f"data/round711-training-domain-{domain}";m=json.loads((d/"manifest.json").read_text());v=json.loads((d/"verification.json").read_text())
  if v.get("status")!="passed" or not v.get("domain_aggregation_authorized") or v.get("manifest_id")!=m.get("manifest_id"):raise SystemExit(f"domain {domain} is not verified")
  with np.load(d/"action-pairs.npz",allow_pickle=False) as source:arrays.append({k:source[k].copy() for k in source.files})
  bindings.append({"domain_index":domain,"manifest_id":m["manifest_id"],"verification_evidence_id":v["evidence_id"],"tensor_sha256":m["tensor_sha256"]})
 keys=arrays[0].keys();combined={k:np.concatenate([a[k] for a in arrays],axis=0) for k in keys};out=root/"data/round711-aggregated-training-domains";out.mkdir(parents=True,exist_ok=True);tp=out/"action-pairs.npz";np.savez_compressed(tp,**combined);m={"schema":"worldmodel.round711.aggregated-training-domains.v1","round":711,"status":"aggregation_complete_training_unopened","domain_count":6,"task_count":3,"initial_state_count":216,"first_branch_count":1728,"action_pair_count":len(combined["state"]),"domain_bindings":bindings,"prior_evaluation_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round711_nested_domain_safe_correction_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
