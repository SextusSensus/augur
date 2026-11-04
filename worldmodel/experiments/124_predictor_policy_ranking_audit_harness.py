"""Round 124: reconstruct initial rankings against matched realized programs."""
from __future__ import annotations

from collections import defaultdict
import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from src.calibrated_inertial_planner import rank_candidates
from src.calibrated_inertial_transition import from_dict as calibrated_from_dict
from src.physical_receding_horizon import rank_physical_candidates
from src.residual_gain_calibration import from_dict as local_from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round124_predictor_policy_ranking_audit.json"


def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename); value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value


R121=module("r121","121_calibrated_receding_horizon_harness.py"); R114=R121.R114
def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key): return (CONFIG.parent/c[key]).resolve()


def summary(rows):
    discriminative=[r for r in rows if r["old_sequence"]!=r["calibrated_sequence"]]
    def accuracy(name): return float(np.mean([r[f"{name}_predicted_preference"]==r["realized_preference"] for r in discriminative])) if discriminative else 1.0
    return {
        "pairs":len(rows), "selection_agreement":float(np.mean([r["old_sequence"]==r["calibrated_sequence"] for r in rows])),
        "discriminative_pairs":len(discriminative), "old_realized_mean_cost":float(np.mean([r["old_realized_cost"] for r in rows])), "calibrated_realized_mean_cost":float(np.mean([r["calibrated_realized_cost"] for r in rows])),
        "old_realized_win_rate":float(np.mean([r["old_realized_cost"]<r["calibrated_realized_cost"] for r in rows])),
        "old_preference_accuracy":accuracy("old"), "calibrated_preference_accuracy":accuracy("calibrated"),
        "old_two_program_regret":float(np.mean([r["old_realized_cost"]-min(r["old_realized_cost"],r["calibrated_realized_cost"]) for r in rows])),
        "calibrated_two_program_regret":float(np.mean([r["calibrated_realized_cost"]-min(r["old_realized_cost"],r["calibrated_realized_cost"]) for r in rows])),
        "old_selected_score_mae":float(np.mean([abs(r["old_selected_predicted_score"]-r["old_realized_cost"]) for r in rows])),
        "calibrated_selected_score_mae":float(np.mean([abs(r["calibrated_selected_predicted_score"]-r["calibrated_realized_cost"]) for r in rows])),
    }


def compute():
    c=load(CONFIG); c109=load(resolve(c,"round109_config")); c63=load(resolve(c,"round63_config")); c86=load(resolve(c,"round86_config")); e121=load(resolve(c,"round121_evidence")); e123=load(resolve(c,"round123_evidence")); old=local_from_dict(load(resolve(c,"round113_checkpoint"))["model"]); calibrated=calibrated_from_dict(load(resolve(c,"round120_checkpoint"))["model"])
    partitions=("source","friction_external","velocity_external","joint_external"); populations={p:{x["context_id"]:x for x in R121.contexts(c,c109,c63,p)} for p in partitions}; frictions=sorted({x["friction"] for values in populations.values() for x in values.values()}); client=R114.SubstrateClient(resolve(c,"simulator"))
    try: latents={f:R114.identify(client,c63,f) for f in frictions}
    finally: client.close()
    records={}; reconstruction=True
    for p in partitions:
        fixed={(r["context_id"],tuple(r["goal"])):r for r in e121["records"][p] if r["policy"]=="fixed"}; committed={(r["context_id"],tuple(r["goal"])):r for r in e123["records"][p]}; rows=[]
        for k in sorted(fixed):
            a,b=fixed[k],committed[k]; context=populations[p][a["context_id"]]; contact=c63["object_side_m"]/2+c63["pusher_radius_m"]; relative=[-(contact+context["surface_gap_m"]),context["lateral_offset_m"]]; objective=R114.objective(c,a["goal"]); latent=latents[a["friction"]]
            od=rank_physical_candidates(old,c86["sequences"],sorted(c63["actions"]),c63["actions"],relative,a["initial_velocity_m_s"],latent,objective,4,4); nd=rank_candidates(calibrated,c86["sequences"],sorted(c63["actions"]),c63["actions"],relative,a["initial_velocity_m_s"],latent,objective,4)
            reconstruction &= od.sequence_id==a["sequence_ids"][0] and nd.sequence_id==b["sequence_id"] and a["actions"]==c86["sequences"][od.sequence_id] and b["actions"]==c86["sequences"][nd.sequence_id]
            os=dict(od.scores); ns=dict(nd.scores); realized="old" if a["cost"]<b["cost"] else "calibrated" if b["cost"]<a["cost"] else "tie"; old_pref="old" if os[od.sequence_id]<os[nd.sequence_id] else "calibrated" if os[nd.sequence_id]<os[od.sequence_id] else "tie"; new_pref="old" if ns[od.sequence_id]<ns[nd.sequence_id] else "calibrated" if ns[nd.sequence_id]<ns[od.sequence_id] else "tie"
            rows.append({"context_id":a["context_id"],"partition":p,"friction":a["friction"],"initial_velocity_m_s":a["initial_velocity_m_s"],"goal":a["goal"],"old_sequence":od.sequence_id,"calibrated_sequence":nd.sequence_id,"old_realized_cost":a["cost"],"calibrated_realized_cost":b["cost"],"realized_preference":realized,"old_predicted_preference":old_pref,"calibrated_predicted_preference":new_pref,"old_selected_predicted_score":os[od.sequence_id],"calibrated_selected_predicted_score":ns[nd.sequence_id],"old_score_for_calibrated_program":os[nd.sequence_id],"calibrated_score_for_old_program":ns[od.sequence_id]})
        records[p]=rows
    results={}
    for p,rows in records.items():
        by_friction=defaultdict(list); by_goal=defaultdict(list)
        for row in rows: by_friction[f'{row["friction"]:.2f}'].append(row); by_goal[json.dumps(row["goal"],separators=(",",":"))].append(row)
        results[p]={"overall":summary(rows),"by_friction":{k:summary(v) for k,v in sorted(by_friction.items())},"by_goal":{k:summary(v) for k,v in sorted(by_goal.items())}}
    failed=(results["friction_external"]["overall"],results["joint_external"]["overall"]); old_better=all(x["old_two_program_regret"]<x["calibrated_two_program_regret"] for x in failed); old_more_accurate=all(x["old_preference_accuracy"]>x["calibrated_preference_accuracy"] for x in failed)
    zero=[row for p in ("friction_external","joint_external") for row in records[p] if row["goal"]==[0.0,0.0]]
    return {"lineage":{k:sha(resolve(c,k)) for k in ("round123_evidence","round121_evidence","round120_checkpoint","round113_checkpoint","simulator")},"population":{p:len(v) for p,v in records.items()},"exact_ranking_and_execution_reconstruction":bool(reconstruction),"results":results,"zero_goal_failed_partitions":summary(zero),"interpretation":{"old_lower_regret_on_failed_partitions":old_better,"old_more_accurate_on_failed_partitions":old_more_accurate,"priority":"short_horizon_transfer_cue" if old_better and old_more_accurate else "execution_pattern_or_objective_mismatch"},"records":records}


def child(): print(hashlib.sha256(canonical_json(compute())).hexdigest()); return 0
def main():
    c=load(CONFIG); immutable=("round123_evidence","round121_evidence","round120_checkpoint","round113_checkpoint","round63_config","round86_config","simulator"); before={k:sha(resolve(c,k)) for k in immutable}; core=compute(); digest=hashlib.sha256(canonical_json(core)).hexdigest(); remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=300).stdout.strip().splitlines()[-1]; after={k:sha(resolve(c,k)) for k in immutable}; total=sum(core["population"].values())
    gates={"exact_lineage_immutable_inputs":core["lineage"]["round123_evidence"]==c["expected_round123_evidence_sha256"] and core["lineage"]["round121_evidence"]==c["expected_round121_evidence_sha256"] and before==after,"exact_parent_status":load(resolve(c,"round123_evidence"))["passed"] is True and load(resolve(c,"round121_evidence"))["passed"] is False,"exact_population":core["population"]=={"source":720,"friction_external":432,"velocity_external":240,"joint_external":144} and total==1536,"exact_ranking_execution_reconstruction":core["exact_ranking_and_execution_reconstruction"],"complete_stratified_metrics":all(core["results"][p]["by_friction"] and core["results"][p]["by_goal"] for p in core["results"]),"exact_zero_goal_accounting":core["zero_goal_failed_partitions"]["pairs"]==144,"strict_reproducibility":remote==digest and before==after}; gates={k:bool(v) for k,v in gates.items()}; passed=all(gates.values()); evidence={"schema_version":"worldmodel-round124-evidence/1.0","round":124,"title":"Predictor-policy ranking audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact matched localization of predictor-specific program ranking" if passed else "no predictor-ranking diagnostic authority","limits":["two realized programs per context, not exhaustive realized program regret","isolated planar simulator","fixed objectives and program library","no hardware or deployment authority"]}; out=(CONFIG.parent/c["outputs"]["evidence"]).resolve(); out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(json.dumps({k:v for k,v in evidence.items() if k!="records"},indent=2,sort_keys=True)); return 0 if passed else 1
if __name__=="__main__": raise SystemExit(child() if "--digest" in sys.argv else main())
