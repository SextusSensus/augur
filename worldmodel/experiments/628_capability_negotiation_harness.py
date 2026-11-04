#!/usr/bin/env python3
"""Focused capability intersection and lifecycle Gauntlet for Round 628."""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]


def load(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location("round628_negotiator", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("negotiator load")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def request_for(manifest: dict[str, Any], embodiment_id: str, session: str, now: float = 10.0) -> dict[str, Any]:
    families = [item["family"] for item in manifest["embodiments"][embodiment_id]["capabilities"]]
    return {
        "schema": "worldmodel.capability-negotiation-request.v1",
        "protocol_identity": manifest["protocol_identity"],
        "manifest_identity": manifest["manifest_identity"],
        "embodiment_id": embodiment_id,
        "session_id": session,
        "sequence": 0,
        "issued_at_s": now,
        "expires_at_s": now + 30.0,
        "reasoning_required": families,
        "adapter_supported": list(reversed(families)),
        "device_supported": families[1:] + families[:1],
        "gateway_permitted": sorted(families),
        "physical_execution_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "data" / "round-628-compiled-variable-embodiments.json")
    parser.add_argument("--negotiator", type=Path, default=ROOT / "runtime" / "round628_capability_negotiator.py")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    module = load(args.negotiator)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    selections: dict[str, Any] = {}
    binding_checks = 0
    for embodiment_id in sorted(manifest["embodiments"]):
        negotiator = module.Negotiator(manifest)
        request = request_for(manifest, embodiment_id, f"session-{embodiment_id}")
        selection = negotiator.negotiate(request, 10.0)
        declared = {item["family"] for item in manifest["embodiments"][embodiment_id]["capabilities"]}
        require(set(selection["selected_families"]) == declared, "selected capability set")
        require(selection["physical_execution_authorized"] is False, "selection authority")
        for family in selection["selected_families"]:
            binding = {
                "session_id": selection["session_id"], "selection_identity": selection["selection_identity"],
                "manifest_identity": selection["manifest_identity"], "embodiment_identity": selection["embodiment_identity"],
                "family": family, "physical_execution_authorized": False,
            }
            require(negotiator.validate_binding(binding, 20.0, family)["selection_identity"] == selection["selection_identity"], "binding validation")
            binding_checks += 1
        reordered = copy.deepcopy(request)
        for field in ("reasoning_required", "adapter_supported", "device_supported", "gateway_permitted"):
            reordered[field].reverse()
        reordered["session_id"] = f"reordered-{embodiment_id}"
        reordered_selection = module.Negotiator(manifest).negotiate(reordered, 10.0)
        semantic_fields = ("selected_capabilities", "selected_families", "available_intersection", "embodiment_identity", "manifest_identity")
        require(all(selection[field] == reordered_selection[field] for field in semantic_fields), "offer order changed selection semantics")
        selections[embodiment_id] = {"families": selection["selected_families"], "selection_identity": selection["selection_identity"]}

    base = request_for(manifest, "arm6_gripper", "fault")
    faults: dict[str, Callable[[dict[str, Any]], None]] = {
        "manifest_identity": lambda x: x.__setitem__("manifest_identity", "0" * 64),
        "protocol_identity": lambda x: x.__setitem__("protocol_identity", "wrong"),
        "unknown_embodiment": lambda x: x.__setitem__("embodiment_id", "unknown"),
        "duplicate_requirement": lambda x: x["reasoning_required"].append(x["reasoning_required"][0]),
        "unknown_capability": lambda x: x["adapter_supported"].append("unknown"),
        "missing_adapter_capability": lambda x: x["adapter_supported"].pop(),
        "missing_device_capability": lambda x: x["device_supported"].pop(),
        "missing_gateway_capability": lambda x: x["gateway_permitted"].pop(),
        "expired": lambda x: x.__setitem__("expires_at_s", 9.0),
        "excessive_ttl": lambda x: x.__setitem__("expires_at_s", 1000.0),
        "stale_issuance": lambda x: x.__setitem__("issued_at_s", 0.0),
        "future_issuance": lambda x: x.__setitem__("issued_at_s", 20.0),
        "bad_sequence": lambda x: x.__setitem__("sequence", 1),
        "physical_authority": lambda x: x.__setitem__("physical_execution_authorized", True),
        "extra_field": lambda x: x.__setitem__("undeclared", True),
    }
    refusals: dict[str, str] = {}
    for name, mutation in faults.items():
        candidate = copy.deepcopy(base)
        mutation(candidate)
        try:
            module.Negotiator(manifest).negotiate(candidate, 10.0)
            raise AssertionError(f"{name} accepted")
        except ValueError as error:
            refusals[name] = str(error)

    duplicate = module.Negotiator(manifest)
    duplicate.negotiate(base, 10.0)
    try:
        duplicate.negotiate(base, 10.0)
        raise AssertionError("duplicate session accepted")
    except ValueError as error:
        refusals["duplicate_session"] = str(error)

    selection = module.Negotiator(manifest)
    selected = selection.negotiate(request_for(manifest, "arm6_gripper", "binding-fault"), 10.0)
    valid_binding = {"session_id": selected["session_id"], "selection_identity": selected["selection_identity"], "manifest_identity": selected["manifest_identity"], "embodiment_identity": selected["embodiment_identity"], "family": selected["selected_families"][0], "physical_execution_authorized": False}
    binding_faults = {
        "expired_binding": (copy.deepcopy(valid_binding), 41.0),
        "selection_mismatch": (copy.deepcopy(valid_binding), 20.0),
        "unsupported_family": (copy.deepcopy(valid_binding), 20.0),
        "binding_authority": (copy.deepcopy(valid_binding), 20.0),
    }
    binding_faults["selection_mismatch"][0]["selection_identity"] = "0" * 64
    binding_faults["unsupported_family"][0]["family"] = "unknown"
    binding_faults["binding_authority"][0]["physical_execution_authorized"] = True
    for name, (binding, now) in binding_faults.items():
        try:
            selection.validate_binding(binding, now)
            raise AssertionError(f"{name} accepted")
        except ValueError as error:
            refusals[name] = str(error)

    result = {
        "embodiment_selections": selections,
        "selected_typed_capabilities": sum(len(item["families"]) for item in selections.values()),
        "valid_lifecycle_bindings": binding_checks,
        "offer_order_invariance": True,
        "atomic_refusals": refusals,
        "physical_execution_authorized": False,
    }
    evidence = {"schema": "worldmodel.round628-capability-negotiation-evidence.v1", "status": "pass", "results": result, "evidence_identity": hashlib.sha256(canonical(result)).hexdigest(), "physical_execution_authorized": False}
    if args.output:
        args.output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"schema": "worldmodel.round628-capability-negotiation-evidence.v1", "status": "fail", "error": str(error), "physical_execution_authorized": False}, sort_keys=True))
        raise SystemExit(1)
