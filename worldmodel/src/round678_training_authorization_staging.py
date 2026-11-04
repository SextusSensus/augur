"""Stage a verified true Round 678 authorization package at verifier-canonical paths."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.round678_training_authorization_package import verify_package
from src.round678_protected_comparison_custody import canonical_id, sha256


class Round678TrainingAuthorizationStagingError(ValueError):
    """Raised before false, stale, repeated, or lossy authorization staging."""


def stage(root: Path, package: Path, output: Path) -> dict[str, Any]:
    manifest_path=package/"authorization-package.json"
    manifest=json.loads(manifest_path.read_text(encoding="utf-8")); sources={path.name:json.loads(path.read_text(encoding="utf-8")) for path in package.glob("*.authorization.json")}
    try: verification=verify_package(root,manifest,sources,require_authorized=True)
    except Exception as exc: raise Round678TrainingAuthorizationStagingError("true current four-run authorization package is required") from exc
    if output.exists(): raise Round678TrainingAuthorizationStagingError("canonical authorization directory already exists")
    output.mkdir(parents=True)
    staged={}
    for source_name,record in sources.items():
        run_id=record["run_id"]; source=package/source_name; destination=output/f"{run_id}.json"; destination.write_bytes(source.read_bytes()); staged[run_id]={"source_path":str(source),"source_sha256":sha256(source),"staged_path":str(destination),"staged_sha256":sha256(destination)}
        if staged[run_id]["source_sha256"]!=staged[run_id]["staged_sha256"]: raise Round678TrainingAuthorizationStagingError("staged authorization bytes differ")
    receipt={"schema":"worldmodel.round678.training-authorization-staging-receipt.v1","round":678,"package_id":manifest["package_id"],"package_verification_id":canonical_id(verification),"staged_run_count":len(staged),"staged":staged,"all_bytes_exact":True,"optimizer_created":False,"optimizer_steps_executed":0,"training_executed":False,"protected_access_count":0,"hardware_dispatch_count":0}; receipt["receipt_id"]=canonical_id(receipt); (output/"staging-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8"); return receipt


__all__=["Round678TrainingAuthorizationStagingError","stage"]
