from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round741-selection-tensors";path=d/"selection.npz";m=json.loads((d/"manifest.json").read_text());mid=m.pop("manifest_id");cv=json.loads((root/"data/round741-fresh-evaluation-corpus/verification.json").read_text());tr=json.loads((root/"build-round741-distributional-tail/training-result.json").read_text());parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text())
 with np.load(path,allow_pickle=False) as z:x={k:z[k].copy() for k in z.files}
 c={"identity":mid==canonical_id(m),"hash":m.get("selection_artifact_sha256")==sha256(path),"corpus_bound":m.get("corpus_verification_evidence_id")==cv.get("evidence_id") and cv.get("status")=="passed","training_bound":m.get("training_result_id")==tr.get("result_id"),"parent_bound":m.get("parent_training_result_id")==parent.get("result_id"),"shape":x["history"].shape==(128,8,204) and x["candidate_features"].shape==(128,8,273) and x["target_utility"].shape==(128,8),"selection_only":set(x["seed_block"].tolist())=={0} and m.get("accessed_roles")==["selection"] and m.get("calibration_opened") is False,"finite":all(np.isfinite(x[k]).all() for k in ("history","candidate_features","target_utility","target_regret")),"regret_exact":np.allclose(x["target_regret"],x["target_utility"].max(1)[:,None]-x["target_utility"]),"firewall":m.get("outer_collected") is False and m.get("round684_seeds_opened") is False};c={k:bool(v) for k,v in c.items()};e={"schema":"worldmodel.round741.selection-tensors-verification.v1","round":741,"status":"passed" if all(c.values()) else "failed","checks_passed":sum(c.values()),"checks_total":len(c),"checks":c,"manifest_id":mid,"selection_authorized":all(c.values()),"calibration_status":"sealed","round684_seeds_opened":False};e["evidence_id"]=canonical_id(e);(d/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));raise SystemExit(0 if all(c.values()) else 1)
if __name__=="__main__":main()
