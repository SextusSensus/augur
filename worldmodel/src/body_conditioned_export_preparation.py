"""Signed, non-authorized export preparation for Round 633."""
from __future__ import annotations
import base64, hashlib, json, shutil, tempfile
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from .contracts import ContractValidationError
from .body_conditioned_evaluation_lifecycle import inspect_lifecycle_package

DEV_SEED=hashlib.sha256(b"worldmodel-round633-development-fixture-signing-key-v1").digest()
EVIDENCE_NAMES=("round-633-training-recipe-evidence.json","round-633-execution-bundle-evidence.json","round-633-train-only-normalization-evidence.json","round-633-deterministic-sampler-evidence.json","round-633-optimizer-scheduler-state-evidence.json","round-633-atomic-resume-checkpoint-evidence.json","round-633-validation-selection-boundary-evidence.json","round-633-calibration-final-test-lifecycle-evidence.json")
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def build_export_package(lifecycle:Path,selection:Path,checkpoint:Path,recipe:Path,evidence_dir:Path,output:Path)->dict[str,Any]:
    life=inspect_lifecycle_package(lifecycle,selection,checkpoint); cp=json.loads((checkpoint/"checkpoint.json").read_text()); compiled=json.loads((recipe/"compiled_recipe.json").read_text())
    lineage={}
    for name in EVIDENCE_NAMES:
        value=json.loads((evidence_dir/name).read_text())
        if value.get("status")!="pass" or not value.get("seal_gate_closed"):raise ContractValidationError("upstream gate not closed")
        lineage[str(value["seal_gate"])]=value["evidence_identity"]
    runtime={"schema":"worldmodel.body-conditioned-runtime-manifest.v1","model_family":"body-conditioned-physics-graph-core","parameter_count":893476,"weights":"model.safetensors","weights_state":"initialized-untrained-fixture","selection_id":life["selected"]["selection_id"],"lifecycle_final_state_id":life["finalized"]["state_id"],"compiled_recipe_id":compiled["compiled_recipe_id"],"input_contract":"round631-body-conditioned-state-action-contact-v1","output_contract":"analytic-residual-next-state-events-uncertainty-v1","deployable":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
    status={"schema":"worldmodel.body-conditioned-export-status.v1","fixture_only":True,"initialized_only":True,"trained":False,"evaluated":False,"calibrated":False,"final_test_executed":False,"deployable":False,"weights_activatable":False,"production_signature":False,"signing_key_class":"development-fixture","dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False}
    card="# Body-Conditioned Physics Graph Core — Untrained Export Fixture\n\nThis package verifies serialization and runtime interfaces only. Its weights are the Round 631 initialization; no user-data training, actual calibration, or final testing occurred. It must not control a simulator or robot.\n\n## Intended architecture\n\nNon-visual structured state/action/contact reasoning with an analytic physics proposal and bounded learned residual and event/uncertainty heads.\n\n## Prohibited claims\n\nNo learned quality, generalization, safety, simulation, hardware, deployment, or physical-execution authority is granted.\n"
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as td:
        t=Path(td);shutil.copy2(checkpoint/"model.safetensors",t/"model.safetensors");(t/"runtime-manifest.json").write_bytes(canonical(runtime));(t/"status.json").write_bytes(canonical(status));(t/"MODEL_CARD.md").write_text(card,encoding="utf-8")
        export={"schema":"worldmodel.body-conditioned-signed-export-manifest.v1","lineage_evidence_identities":lineage,"checkpoint_id":cp["checkpoint_id"],"files":{n:sha((t/n).read_bytes()) for n in ("model.safetensors","runtime-manifest.json","status.json","MODEL_CARD.md")}}
        export["export_id"]=sha(canonical(export));(t/"export-manifest.json").write_bytes(canonical(export))
        key=Ed25519PrivateKey.from_private_bytes(DEV_SEED);public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);signature=key.sign((t/"export-manifest.json").read_bytes())
        sig={"schema":"worldmodel.ed25519-export-signature.v1","key_class":"development-fixture","production_trusted":False,"algorithm":"Ed25519","public_key_base64":base64.b64encode(public).decode(),"signature_base64":base64.b64encode(signature).decode(),"signed_file":"export-manifest.json","signed_file_sha256":sha((t/"export-manifest.json").read_bytes())};(t/"signature.json").write_bytes(canonical(sig))
        artifact={"schema":"worldmodel.body-conditioned-export-artifact-manifest.v1","export_id":export["export_id"],"files":{n:sha((t/n).read_bytes()) for n in (*export["files"],"export-manifest.json","signature.json")}};(t/"artifact_manifest.json").write_bytes(canonical(artifact))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(t,output)
    return inspect_export_package(output)
def inspect_export_package(package:Path)->dict[str,Any]:
    artifact=json.loads((package/"artifact_manifest.json").read_text());expected={"model.safetensors","runtime-manifest.json","status.json","MODEL_CARD.md","export-manifest.json","signature.json"}
    if artifact.get("schema")!="worldmodel.body-conditioned-export-artifact-manifest.v1" or set(artifact.get("files",{}))!=expected:raise ContractValidationError("invalid export artifact manifest")
    for name in expected:
        if sha((package/name).read_bytes())!=artifact["files"][name]:raise ContractValidationError("export receipt mismatch")
    export=json.loads((package/"export-manifest.json").read_text());scientific={k:v for k,v in export.items() if k!="export_id"}
    if export.get("export_id")!=sha(canonical(scientific)) or artifact["export_id"]!=export["export_id"]:raise ContractValidationError("export identity mismatch")
    for name,d in export["files"].items():
        if sha((package/name).read_bytes())!=d:raise ContractValidationError("signed payload mismatch")
    sig=json.loads((package/"signature.json").read_text())
    if sig.get("key_class")!="development-fixture" or sig.get("production_trusted") is not False or sig.get("signed_file_sha256")!=sha((package/"export-manifest.json").read_bytes()):raise ContractValidationError("signature authority mismatch")
    try:Ed25519PublicKey.from_public_bytes(base64.b64decode(sig["public_key_base64"],validate=True)).verify(base64.b64decode(sig["signature_base64"],validate=True),(package/"export-manifest.json").read_bytes())
    except Exception as exc:raise ContractValidationError("invalid export signature") from exc
    runtime=json.loads((package/"runtime-manifest.json").read_text());status=json.loads((package/"status.json").read_text())
    if any(runtime[k] for k in ("deployable","simulation_eligible","hardware_approved","execution_authorized")) or any(status[k] for k in ("trained","evaluated","calibrated","final_test_executed","deployable","weights_activatable","production_signature","physical_execution_authorized")):raise ContractValidationError("export authority escalation")
    if status["fixture_only"] is not True or status["initialized_only"] is not True or status["dataset_rows_consumed_for_training"]!=0 or status["optimizer_steps"]!=0:raise ContractValidationError("export status mismatch")
    if "must not control a simulator or robot" not in (package/"MODEL_CARD.md").read_text():raise ContractValidationError("model card lacks prohibition")
    return {"artifact":artifact,"export":export,"signature":sig,"runtime":runtime,"status":status}
