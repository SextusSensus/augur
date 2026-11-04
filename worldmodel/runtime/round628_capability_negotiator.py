#!/usr/bin/env python3
"""Immutable capability intersection and lifecycle binding for Round 628."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Mapping


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def identity(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def normalized_families(value: Any, declared: set[str], label: str) -> list[str]:
    require(isinstance(value, list) and value and all(isinstance(item, str) and item for item in value), f"{label} capabilities")
    require(len(value) == len(set(value)), f"{label} duplicate capability")
    require(set(value) <= declared, f"{label} unknown capability")
    return sorted(value)


class Negotiator:
    def __init__(self, manifest: Mapping[str, Any]) -> None:
        require(manifest.get("schema") == "worldmodel.compiled-variable-embodiment-manifest.v1", "compiled manifest schema")
        require(isinstance(manifest.get("manifest_identity"), str) and manifest["manifest_identity"] == identity({key: value for key, value in manifest.items() if key != "manifest_identity"}), "compiled manifest identity")
        require(manifest.get("physical_execution_authorized") is False and manifest.get("authority", {}).get("physical_execution_authorized") is False, "manifest authority")
        self.manifest = manifest
        self.selections: dict[str, dict[str, Any]] = {}

    def negotiate(self, request: Any, now_s: Any) -> dict[str, Any]:
        fields = {"schema", "protocol_identity", "manifest_identity", "embodiment_id", "session_id", "sequence", "issued_at_s", "expires_at_s", "reasoning_required", "adapter_supported", "device_supported", "gateway_permitted", "physical_execution_authorized"}
        require(isinstance(request, dict) and set(request) == fields, "negotiation fields")
        require(request["schema"] == "worldmodel.capability-negotiation-request.v1", "negotiation schema")
        require(request["protocol_identity"] == self.manifest["protocol_identity"] and request["manifest_identity"] == self.manifest["manifest_identity"], "negotiation manifest identity")
        require(request["physical_execution_authorized"] is False, "negotiation authority")
        require(isinstance(request["session_id"], str) and request["session_id"] and request["session_id"] not in self.selections, "negotiation session")
        require(isinstance(request["sequence"], int) and not isinstance(request["sequence"], bool) and request["sequence"] == 0, "negotiation sequence")
        require(finite(now_s) and finite(request["issued_at_s"]) and finite(request["expires_at_s"]), "negotiation time")
        now = float(now_s)
        issued = float(request["issued_at_s"])
        expires = float(request["expires_at_s"])
        future = float(self.manifest["timing"]["maximum_future_lead_s"])
        ttl = float(self.manifest["timing"]["negotiation_ttl_s"])
        require(issued <= now + future and issued >= now - float(self.manifest["timing"]["maximum_age_s"]), "negotiation issuance freshness")
        require(expires > now and expires - issued <= ttl, "negotiation expiry")
        embodiment_id = request["embodiment_id"]
        require(embodiment_id in self.manifest["embodiments"], "negotiation embodiment")
        embodiment = self.manifest["embodiments"][embodiment_id]
        declared_by_family = {item["family"]: item for item in embodiment["capabilities"]}
        declared = set(declared_by_family)
        required = normalized_families(request["reasoning_required"], declared, "reasoning")
        adapter = normalized_families(request["adapter_supported"], declared, "adapter")
        device = normalized_families(request["device_supported"], declared, "device")
        gateway = normalized_families(request["gateway_permitted"], declared, "gateway")
        intersection = sorted(set(adapter) & set(device) & set(gateway))
        require(set(required) <= set(intersection), "required capability unavailable")
        selected = [declared_by_family[family] for family in required]
        normalized_request = {
            **request,
            "reasoning_required": required,
            "adapter_supported": adapter,
            "device_supported": device,
            "gateway_permitted": gateway,
        }
        offer_identity = identity(normalized_request)
        core = {
            "schema": "worldmodel.capability-selection.v1",
            "protocol_identity": self.manifest["protocol_identity"],
            "manifest_identity": self.manifest["manifest_identity"],
            "embodiment_id": embodiment_id,
            "embodiment_identity": embodiment["embodiment_identity"],
            "session_id": request["session_id"],
            "sequence": 0,
            "issued_at_s": issued,
            "expires_at_s": expires,
            "offer_identity": offer_identity,
            "selected_capabilities": selected,
            "selected_families": required,
            "available_intersection": intersection,
            "virtual_dispatch_requires_gateway": True,
            "physical_execution_authorized": False,
        }
        selection = {**core, "selection_identity": identity(core)}
        self.selections[request["session_id"]] = selection
        return selection

    def validate_binding(self, binding: Any, now_s: Any, expected_family: str | None = None) -> dict[str, Any]:
        require(isinstance(binding, dict) and set(binding) == {"session_id", "selection_identity", "manifest_identity", "embodiment_identity", "family", "physical_execution_authorized"}, "binding fields")
        require(binding["physical_execution_authorized"] is False, "binding authority")
        require(finite(now_s), "binding time")
        require(binding["session_id"] in self.selections, "binding session")
        selection = self.selections[binding["session_id"]]
        require(binding["selection_identity"] == selection["selection_identity"] and binding["manifest_identity"] == selection["manifest_identity"] and binding["embodiment_identity"] == selection["embodiment_identity"], "binding identity")
        require(float(now_s) <= float(selection["expires_at_s"]), "binding expired")
        require(binding["family"] in selection["selected_families"], "binding unsupported family")
        if expected_family is not None:
            require(binding["family"] == expected_family, "binding family")
        return selection


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    try:
        negotiator = Negotiator(json.loads(args.manifest.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        respond({"status": "fatal", "error": str(error), "physical_execution_authorized": False})
        return 2
    for raw in sys.stdin.buffer:
        try:
            request = json.loads(raw)
            require(isinstance(request, dict), "request")
            if request.get("op") == "negotiate":
                require(set(request) == {"op", "request", "now_s"}, "negotiate operation")
                respond({"status": "selected", "selection": negotiator.negotiate(request["request"], request["now_s"]), "physical_execution_authorized": False})
            elif request.get("op") == "validate_binding":
                require(set(request) == {"op", "binding", "now_s", "expected_family"}, "binding operation")
                selection = negotiator.validate_binding(request["binding"], request["now_s"], request["expected_family"])
                respond({"status": "bound", "selection_identity": selection["selection_identity"], "physical_execution_authorized": False})
            elif request.get("op") == "shutdown":
                require(set(request) == {"op"}, "shutdown operation")
                respond({"status": "closed", "physical_execution_authorized": False})
                return 0
            else:
                raise ValueError("unsupported operation")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
            respond({"status": "refused", "error": str(error), "state_advanced": False, "physical_execution_authorized": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
