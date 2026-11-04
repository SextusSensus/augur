"""Round 130: close the candidate suite under lateral reflection."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.closed_passive_decay_rollout import rollout
from src.passive_decay_planner import rank_candidates as old_rank
from src.passive_decay_transition import from_dict
from src.reflection_closed_planner import rank_candidates
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round130_reflection_closed_programs.json"


def module(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/"experiments"/filename);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
R129=module("r129","129_reflection_equivariance_audit_harness.py");R114=R129.R114
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(c,key):return (CONFIG.parent/c[key]).resolve()


def reflection_map(sequences,amap):
    result={}
    for name,sequence in sequences.items():
        mirrored=[amap[a] for a in sequence];matches=[k for k,v in sequences.items() if v==mirrored];result[name]=matches[0] if len(matches)==1 else None
    return result


def core_compute():
    c=load(CONFIG);c63=load(resolve(c,"round63_config"));c86=load(resolve(c,"round86_config"));model=from_dict(load(resolve(c,"round126_checkpoint"))["model"]);original=c86["sequences"];expanded={**original,**c["added_sequences"]};amap,_=R129.maps(c63,c86);old_map=reflection_map(original,amap);new_map=reflection_map(expanded,amap);order=sorted(c63["actions"]);frictions=c63["interpolation_friction"];velocity=c["reflection_velocity_m_s"];mirror_velocity=R129.reflect2(velocity);client=R114.SubstrateClient(resolve(c,"simulator"));old_rows=[];new_rows=[];errors=[]
    try:
        latents={f:R114.identify(client,c63,f) for f in frictions}
        for friction in frictions:
            latent=latents[friction]
            for geometry in c["reflection_geometries"]:
                contact=c63["object_side_m"]/2+c63["pusher_radius_m"];relative=[-(contact+geometry["surface_gap_m"]),geometry["lateral_offset_m"]];mirror_relative=R129.reflect2(relative);op=R114.objective(c,c["reflection_goals_m"][0]);om=R114.objective(c,c["reflection_goals_m"][1]);od1=old_rank(model,original,order,c63["actions"],relative,velocity,latent,op,2);od2=old_rank(model,original,order,c63["actions"],mirror_relative,mirror_velocity,latent,om,2);expected=old_map[od1.sequence_id];old_rows.append({"original":od1.sequence_id,"reflected":od2.sequence_id,"expected":expected,"closed_expected":expected is not None,"selection_equivariant":expected==od2.sequence_id if expected else False});nd1=rank_candidates(model,expanded,order,c63["actions"],relative,velocity,latent,op,2);nd2=rank_candidates(model,expanded,order,c63["actions"],mirror_relative,mirror_velocity,latent,om,2);new_rows.append({"original":nd1.sequence_id,"reflected":nd2.sequence_id,"expected":new_map[nd1.sequence_id],"selection_equivariant":new_map[nd1.sequence_id]==nd2.sequence_id})
                for name,sequence in expanded.items():
                    a=rollout(model,sequence,order,c63["actions"],relative,velocity,latent)[-1];mirrored=[amap[x] for x in sequence];b=rollout(model,mirrored,order,c63["actions"],mirror_relative,mirror_velocity,latent)[-1];av=np.asarray([*a.displacement_m,*a.velocity_m_s,a.cumulative_impulse_n_s]);bv=np.asarray([*b.displacement_m,*b.velocity_m_s,b.cumulative_impulse_n_s]);errors.append((R129.reflect5(av)-bv).tolist())
    finally:client.close()
    old_closed=[x for x in old_rows if x["closed_expected"]];values=np.asarray(errors);original_unchanged=all(expanded[k]==v for k,v in original.items());added_exact=all(new_map[k] in original for k in c["added_sequences"])
    return {"lineage":{"round129_evidence_sha256":sha(resolve(c,"round129_evidence")),"round126_checkpoint_sha256":sha(resolve(c,"round126_checkpoint"))},"suite":{"original_programs":len(original),"added_programs":len(c["added_sequences"]),"expanded_programs":len(expanded),"original_unchanged":original_unchanged,"added_exact_reflections":added_exact,"program_map":new_map,"closure_rate":sum(v is not None for v in new_map.values())/len(new_map)},"population":{"frictions":len(frictions),"geometries":len(c["reflection_geometries"]),"ranking_pairs":len(new_rows),"prediction_pairs":len(errors)},"ranking":{"old_closed_pairs":len(old_closed),"old_equivariance_rate":float(np.mean([x["selection_equivariant"] for x in old_closed])) if old_closed else 0.0,"expanded_equivariance_rate":float(np.mean([x["selection_equivariant"] for x in new_rows])),"old_records":old_rows,"expanded_records":new_rows},"model":{"aggregate_reflection_rmse":float(np.sqrt(np.mean(values*values))),"coordinate_rmse":np.sqrt(np.mean(values*values,axis=0)).tolist()},"interpretation":{"library_violation_repaired":all(v is not None for v in new_map.values()),"ranking_equivariance_complete":all(x["selection_equivariant"] for x in new_rows),"priority":"model_equivariance" if not all(x["selection_equivariant"] for x in new_rows) else "mirrored_velocity_evaluation"},"checkpoint":{"schema_version":"worldmodel-reflection-closed-program-suite/1.0","sequences":expanded,"reflection_map":new_map}}


def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
    c=load(CONFIG);immutable=("round129_evidence","round126_checkpoint","round63_config","round86_config","simulator");before={k:sha(resolve(c,k)) for k in immutable};core=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=300).stdout.strip().splitlines()[-1];after={k:sha(resolve(c,k)) for k in immutable};gates={"exact_lineage_immutable_inputs":core["lineage"]["round129_evidence_sha256"]==c["expected_round129_evidence_sha256"] and before==after,"exact_original_preservation":core["suite"]["original_programs"]==12 and core["suite"]["original_unchanged"],"exact_three_mirror_additions":core["suite"]["added_programs"]==3 and core["suite"]["added_exact_reflections"],"exact_reflection_closure":core["suite"]["expanded_programs"]==15 and core["suite"]["closure_rate"]==1.0,"exact_population":core["population"]=={"frictions":3,"geometries":3,"ranking_pairs":9,"prediction_pairs":135},"finite_ranking_model":np.isfinite([core["ranking"]["old_equivariance_rate"],core["ranking"]["expanded_equivariance_rate"],core["model"]["aggregate_reflection_rmse"],*core["model"]["coordinate_rmse"]]).all(),"strict_reproducibility":remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round130-evidence/1.0","round":130,"title":"Reflection-closed program suite","passed":passed,"project_complete":False,"gates":gates,**core,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"exact reflection closure of the candidate program suite" if passed else "no reflection-closed suite authority","limits":["structural program-library result","physical model remains unchanged and may be non-equivariant","no realized controller execution","isolated planar simulator","no hardware or deployment authority"]};cp=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve();out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();cp.write_text(json.dumps({"program_suite":core["checkpoint"],"accepted":passed},indent=2,sort_keys=True)+"\n",encoding="utf-8");out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps({k:v for k,v in evidence.items() if k!="checkpoint"},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
