#!/usr/bin/env python3
from pathlib import Path
from src.body_conditioned_trusted_action_registry import build_signed_action_registry
if __name__=="__main__":
 root=Path(__file__).resolve().parent;result=build_signed_action_registry(root/"examples/round635_safety_action_registry/registry-source.json",root/"examples/round635_safety_action_registry/trust.json",root/"packages/round-635-trusted-action-registry");print(result["registry"]["registry_digest"])
