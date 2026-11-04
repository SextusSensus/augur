from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id, sha256
from src.round741_evaluation_tensors import role_arrays

def main()->None:
 root=Path(__file__).resolve().parent; corpus=root/"data/round741-fresh-evaluation-corpus"; cv=json.loads((corpus/"verification.json").read_text()); training=json.loads((root/"build-round741-distributional-tail/training-result.json").read_text());parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text())
 if cv.get("status")!="passed" or not cv.get("selection_tensorization_authorized"):raise SystemExit("Round741 selection tensorization is not authorized")
 with np.load(corpus/"counterfactuals.npz",allow_pickle=False) as z:source={k:z[k].copy() for k in z.files}
 arrays=role_arrays(root,source,0,parent["runs"]);out=root/"data/round741-selection-tensors";out.mkdir(exist_ok=True);path=out/"selection.npz";np.savez_compressed(path,**arrays)
 manifest={"schema":"worldmodel.round741.selection-tensors.v1","round":741,"status":"complete_pending_independent_verification","corpus_verification_evidence_id":cv["evidence_id"],"training_result_id":training["result_id"],"parent_training_result_id":parent["result_id"],"role":"selection","seed_block":0,"state_count":int(len(arrays["history"])),"candidate_count":8,"candidate_width":int(arrays["candidate_features"].shape[-1]),"selection_artifact_sha256":sha256(path),"accessed_roles":["selection"],"calibration_opened":False,"outer_collected":False,"round684_seeds_opened":False};manifest["manifest_id"]=canonical_id(manifest);(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n");print(json.dumps(manifest,indent=2))
if __name__=="__main__":main()
