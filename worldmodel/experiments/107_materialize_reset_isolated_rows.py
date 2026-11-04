"""Materialize the independently validated Round 105 rows for model-only audits."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.vector_dynamics import canonical_json
def module(name,file):s=importlib.util.spec_from_file_location(name,ROOT/'experiments'/file);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
R105=module('r105','105_probe_task_episode_isolation_harness.py');CONFIG=ROOT/'configs'/'round107_sparse_mechanism_state_action.json'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
 c=load(CONFIG);c105=load((CONFIG.parent/c['round105_config']).resolve());c99=load((CONFIG.parent/c105['round99_config']).resolve());c63=load((CONFIG.parent/c105['round63_config']).resolve());c86=load((CONFIG.parent/c99['round86_config']).resolve());e81=load((CONFIG.parent/c99['round81_evidence']).resolve());spec,rows,continuity=R105.isolated_generate(c105,c99,c63,c86,e81);audit=dict(R105.RESET_AUDIT);groups={x['group_id']for x in rows};source=[x for x in rows if x['role']=='calibration'];external=[x for x in rows if x['role']=='interpolation_test']
 assert len(rows)==6912 and len(source)==4320 and len(external)==2592 and len(groups)==576 and audit['episode_resets']==6912 and audit['probe_state_copies']==0 and audit['all_rows_marked_reset']and continuity
 payload={'schema_version':'worldmodel-sealed-reset-isolated-rows/1.0','source_evidence_sha256':hashlib.sha256((CONFIG.parent/c['round105_evidence']).resolve().read_bytes()).hexdigest(),'protocol':{'anchor_count':len(spec.anchor_histories),'branch_horizon':spec.branch_horizon,'action_names':list(spec.action_names)},'audit':audit,'rows':rows};payload['content_sha256']=hashlib.sha256(canonical_json(payload)).hexdigest();path=(CONFIG.parent/c['sealed_dataset']).resolve();path.write_text(json.dumps(payload,indent=2,sort_keys=True)+'\n',encoding='utf-8');print(json.dumps({'path':str(path),'rows':len(rows),'content_sha256':payload['content_sha256'],'file_sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
