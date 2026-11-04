"""Portable, self-contained JSONL packages for body-conditioned transitions."""
from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
from typing import Any
from .body_conditioned_company_mapping import inspect_company_mapping
from .body_conditioned_dataset import validate_transition_record
from .contracts import ContractValidationError

ROOT=Path(__file__).resolve().parents[1]
ROLES=("train","validation","calibration","test")
def _bytes(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def _sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def _load(p:Path)->dict[str,Any]:
 try:v=json.loads(p.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError("dataset package JSON is unreadable") from e
 _reject(not isinstance(v,dict),"dataset package JSON root differs");return v
def _records(path:Path)->list[tuple[dict[str,Any],Any]]:
 try:lines=path.read_text(encoding="utf-8").splitlines()
 except OSError as e:raise ContractValidationError("transition JSONL is unreadable") from e
 _reject(not lines or any(not line.strip() for line in lines),"transition JSONL contains empty rows");result=[]
 for index,line in enumerate(lines):
  try:raw=json.loads(line)
  except json.JSONDecodeError as e:raise ContractValidationError(f"transition JSONL row {index} is invalid") from e
  _reject(not isinstance(raw,dict),f"transition JSONL row {index} differs");result.append((raw,validate_transition_record(raw)))
 return result
def build_graph_dataset_package(records_path:Path,mapping_package:Path,output_directory:Path)->dict[str,Any]:
 records_path=records_path.resolve();mapping_package=mapping_package.resolve();mapping=inspect_company_mapping(mapping_package);compiled=_load(mapping_package/"compiled_mapping.json");rows=_records(records_path);receipts=[];counts={role:0 for role in ROLES}
 for raw,row in rows:
  _reject(row.identity["embodiment_id"]!=mapping["embodiment_id"] or row.identity["protocol_identity"]!=compiled["protocol_identity"] or row.identity["capability_manifest_sha256"]!=compiled["capability_manifest_sha256"] or row.identity["frame_id"]!=compiled["frame_id"],"record and company mapping identity differ")
  _reject(row.pre.action_mask.tolist()!=mapping["action_mask"] or row.pre.goal_mask.tolist()!=mapping["goal_mask"],"record channels differ from company mapping")
  _reject(row.post.action_mask.tolist()!=mapping["action_mask"] or row.post.goal_mask.tolist()!=mapping["goal_mask"],"post record channels differ from company mapping")
  receipts.append(row.canonical_sha256);counts[row.role]+=1
 _reject(len(set(receipts))!=len(receipts),"transition receipt is duplicated");_reject(any(counts[role]==0 for role in ROLES),"dataset does not contain every isolated role")
 canonical=b"".join(_bytes(raw) for raw,_ in rows);scientific={"schema":"worldmodel.portable-body-conditioned-dataset.v1","mapping_id":mapping["mapping_id"],"embodiment_id":mapping["embodiment_id"],"record_count":len(rows),"role_counts":counts,"record_receipts":receipts,"records_sha256":hashlib.sha256(canonical).hexdigest(),"authority":{"training_executed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
 dataset_id=hashlib.sha256(_bytes(scientific)).hexdigest();dataset={**scientific,"dataset_id":dataset_id};status={"portable":True,"self_contained":True,"records_validated":True,"training_executed":False,"physical_execution_authorized":False};output_directory=output_directory.resolve();_reject(output_directory!=ROOT and ROOT not in output_directory.parents,"dataset output escapes workspace");_reject(output_directory.exists(),"dataset output already exists");temporary=output_directory.with_name(output_directory.name+".tmp-"+dataset_id[:16]);_reject(temporary.exists(),"temporary dataset output exists")
 try:
  temporary.mkdir(parents=True);(temporary/"mapping").mkdir()
  (temporary/"records.jsonl").write_bytes(canonical);(temporary/"dataset.json").write_bytes(_bytes(dataset));(temporary/"status.json").write_bytes(_bytes(status))
  for source in mapping_package.iterdir():
   if source.is_file():shutil.copy2(source,temporary/"mapping"/source.name)
  files={p.relative_to(temporary).as_posix():_sha(p) for p in temporary.rglob("*") if p.is_file()};manifest={"schema":"worldmodel.portable-body-conditioned-dataset-manifest.v1","dataset_id":dataset_id,"files":dict(sorted(files.items()))};(temporary/"artifact_manifest.json").write_bytes(_bytes(manifest));temporary.rename(output_directory)
 except Exception:
  if temporary.exists():shutil.rmtree(temporary)
  raise
 return inspect_graph_dataset_package(output_directory)
def inspect_graph_dataset_package(directory:Path)->dict[str,Any]:
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json");dataset=_load(directory/"dataset.json");status=_load(directory/"status.json");mapping=inspect_company_mapping(directory/"mapping");files={p.relative_to(directory).as_posix():_sha(p) for p in directory.rglob("*") if p.is_file() and p.relative_to(directory).as_posix()!="artifact_manifest.json"}
 _reject(manifest!={"schema":"worldmodel.portable-body-conditioned-dataset-manifest.v1","dataset_id":dataset.get("dataset_id"),"files":dict(sorted(files.items()))},"dataset manifest differs");rows=_records(directory/"records.jsonl");receipts=[row.canonical_sha256 for _,row in rows];counts={role:sum(row.role==role for _,row in rows) for role in ROLES};canonical=(directory/"records.jsonl").read_bytes()
 scientific={k:v for k,v in dataset.items() if k!="dataset_id"};_reject(dataset.get("dataset_id")!=hashlib.sha256(_bytes(scientific)).hexdigest() or dataset.get("records_sha256")!=hashlib.sha256(canonical).hexdigest() or dataset.get("record_receipts")!=receipts or dataset.get("role_counts")!=counts or dataset.get("record_count")!=len(rows) or dataset.get("mapping_id")!=mapping["mapping_id"],"dataset semantic receipt differs")
 _reject(status!={"portable":True,"self_contained":True,"records_validated":True,"training_executed":False,"physical_execution_authorized":False},"dataset status differs")
 return {"dataset_id":dataset["dataset_id"],"mapping_id":mapping["mapping_id"],"record_count":len(rows),"role_counts":counts,"records_sha256":dataset["records_sha256"],"status":status}
__all__=["build_graph_dataset_package","inspect_graph_dataset_package"]
