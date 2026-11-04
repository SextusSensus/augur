from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256
from src.round741_evaluation_tensors import role_arrays

def main()->None:
 root=Path(__file__).resolve().parent;sv=json.loads((root/"build-round741-distributional-tail/selection-verification.json").read_text());corpus=root/"data/round741-fresh-evaluation-corpus";cv=json.loads((corpus/"verification.json").read_text());parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text())
 if sv.get("status")!="passed" or not sv.get("calibration_tensorization_authorized"):raise SystemExit("Round741 calibration remains sealed")
 with np.load(corpus/"counterfactuals.npz",allow_pickle=False) as z:source={k:z[k].copy() for k in z.files}
 a=role_arrays(root,source,1,parent["runs"]);out=root/"data/round741-calibration-tensors";out.mkdir(exist_ok=True);path=out/"calibration.npz";np.savez_compressed(path,**a);m={"schema":"worldmodel.round741.calibration-tensors.v1","round":741,"status":"complete_pending_independent_verification","selection_verification_evidence_id":sv["evidence_id"],"corpus_verification_evidence_id":cv["evidence_id"],"parent_training_result_id":parent["result_id"],"state_count":128,"candidate_width":273,"calibration_artifact_sha256":sha256(path),"accessed_roles":["calibration"],"outer_collected":False,"round684_seeds_opened":False};m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
