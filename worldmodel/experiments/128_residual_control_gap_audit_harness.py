"""Round 128: immutable stratification of the remaining realized control gap."""
from __future__ import annotations
from collections import Counter,defaultdict
import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];CONFIG=ROOT/"configs"/"round128_residual_control_gap_audit.json"
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def key(r):return (r["context_id"],tuple(r["goal"]))


def summary(rows):
    return {"pairs":len(rows),"passive_mean_cost":float(np.mean([r["passive_cost"] for r in rows])),"fixed_mean_cost":float(np.mean([r["fixed_cost"] for r in rows])),"old_calibrated_mean_cost":float(np.mean([r["old_calibrated_cost"] for r in rows])),"passive_minus_fixed":float(np.mean([r["passive_cost"]-r["fixed_cost"] for r in rows])),"passive_minus_old_calibrated":float(np.mean([r["passive_cost"]-r["old_calibrated_cost"] for r in rows])),"passive_fixed_win_rate":float(np.mean([r["passive_cost"]<r["fixed_cost"] for r in rows])),"passive_old_win_rate":float(np.mean([r["passive_cost"]<r["old_calibrated_cost"] for r in rows])),"first_programs":dict(sorted(Counter(r["passive_first_program"] for r in rows).items()))}


def stratify(rows,label):
    groups=defaultdict(list)
    for r in rows:
        if label=="friction":value=f'{r["friction"]:.2f}'
        elif label=="goal":value=json.dumps(r["goal"],separators=(",",":"))
        elif label=="velocity":value=json.dumps(r["initial_velocity_m_s"],separators=(",",":"))
        elif label=="friction_goal":value=f'{r["friction"]:.2f}|{json.dumps(r["goal"],separators=(",",":"))}'
        else:raise ValueError(label)
        groups[value].append(r)
    return {k:summary(v) for k,v in sorted(groups.items())}


def compute():
    c=load(CONFIG);e127=load((CONFIG.parent/c["round127_evidence"]).resolve());e121=load((CONFIG.parent/c["round121_evidence"]).resolve());parts=("source","friction_external","velocity_external","joint_external");records={};results={}
    for p in parts:
        passive={key(r):r for r in e127["records"][p]};old={key(r):r for r in e121["records"][p] if r["policy"]=="calibrated"};fixed={key(r):r for r in e121["records"][p] if r["policy"]=="fixed"};idle={key(r):r for r in e121["records"][p] if r["policy"]=="idle"}
        if not(set(passive)==set(old)==set(fixed)==set(idle)):raise ValueError("Round 128 pair keys differ")
        rows=[]
        for k in sorted(passive):
            a,o,f,i=passive[k],old[k],fixed[k],idle[k];rows.append({"context_id":a["context_id"],"partition":p,"friction":a["friction"],"initial_velocity_m_s":a["initial_velocity_m_s"],"goal":a["goal"],"passive_cost":a["cost"],"old_calibrated_cost":o["cost"],"fixed_cost":f["cost"],"idle_cost":i["cost"],"passive_first_program":a["sequence_ids"][0],"passive_programs":a["sequence_ids"],"passive_actions":a["actions"],"old_first_program":o["sequence_ids"][0],"fixed_program":f["sequence_ids"][0]})
        records[p]=rows;results[p]={"overall":summary(rows),"by_friction":stratify(rows,"friction"),"by_goal":stratify(rows,"goal"),"by_velocity":stratify(rows,"velocity"),"by_friction_goal":stratify(rows,"friction_goal")}
    failed=[r for p in ("friction_external","joint_external") for r in records[p]];goal_gap={g:sum(r["passive_cost"]-r["fixed_cost"] for r in failed if json.dumps(r["goal"],separators=(",",":"))==g) for g in sorted({json.dumps(r["goal"],separators=(",",":")) for r in failed})};dominant=max(goal_gap,key=lambda g:goal_gap[g]);total=sum(max(0,x) for x in goal_gap.values());share=max(0,goal_gap[dominant])/max(total,1e-12)
    return {"lineage":{"round127_evidence_sha256":sha((CONFIG.parent/c["round127_evidence"]).resolve()),"round121_evidence_sha256":sha((CONFIG.parent/c["round121_evidence"]).resolve())},"population":{p:len(v) for p,v in records.items()},"results":results,"failed_partition_goal_gap":goal_gap,"interpretation":{"dominant_goal":dominant,"dominant_positive_gap_share":share,"priority":"closed_loop_idle_reobservation" if dominant=="[0.0,0.0]" and share>=0.5 else "moving_goal_program_effects"},"records":records}


def child():print(hashlib.sha256(canonical(compute())).hexdigest());return 0
def main():
    c=load(CONFIG);p127=(CONFIG.parent/c["round127_evidence"]).resolve();p121=(CONFIG.parent/c["round121_evidence"]).resolve();before=(sha(p127),sha(p121));core=compute();digest=hashlib.sha256(canonical(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=120).stdout.strip().splitlines()[-1];e127=load(p127);e121=load(p121);reconcile=all(abs(core["results"][p]["overall"][f"{name}_mean_cost"]-value)<=1e-12 for p in core["results"] for name,value in (("passive",e127["results"][p]["passive_decay"]["mean_cost"]),("fixed",e121["results"][p]["fixed"]["mean_cost"]),("old_calibrated",e121["results"][p]["calibrated"]["mean_cost"])));gates={"exact_lineage":core["lineage"]["round127_evidence_sha256"]==c["expected_round127_evidence_sha256"] and before==(sha(p127),sha(p121)),"exact_parent_status":e127["passed"] is False and e127["gates"]["all_external_realized_improvement"] is False,"exact_population":core["population"]=={"source":720,"friction_external":432,"velocity_external":240,"joint_external":144},"exact_aggregate_reconciliation":reconcile,"complete_stratification":all(all(core["results"][p][x] for x in ("by_friction","by_goal","by_velocity","by_friction_goal")) for p in core["results"]),"strict_reproducibility":remote==digest and before==(sha(p127),sha(p121))};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round128-evidence/1.0","round":128,"title":"Residual control-gap audit","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==(sha(p127),sha(p121))},"accepted_claim":"exact localization of residual realized control gap" if passed else "no residual-gap diagnostic authority","limits":["post-hoc frozen-record diagnosis","associations are not a controller repair","isolated planar simulator","no hardware or deployment authority"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps({k:v for k,v in evidence.items() if k!="records"},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
