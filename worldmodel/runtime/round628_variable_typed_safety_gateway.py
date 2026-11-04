#!/usr/bin/env python3
"""Independent variable-dimension typed virtual safety gateway for Round 628."""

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


class Gateway:
    def __init__(self, manifest: Mapping[str, Any], selection: Mapping[str, Any], mode: str) -> None:
        require(mode in {"shadow", "virtual_active"}, "gateway mode")
        require(manifest.get("manifest_identity") == selection.get("manifest_identity"), "gateway manifest")
        require(selection.get("schema") == "worldmodel.capability-selection.v1" and selection.get("physical_execution_authorized") is False, "gateway selection")
        embodiment_id = selection["embodiment_id"]
        require(embodiment_id in manifest["embodiments"], "gateway embodiment")
        self.manifest = manifest
        self.selection = selection
        self.embodiment = manifest["embodiments"][embodiment_id]
        require(selection["embodiment_identity"] == self.embodiment["embodiment_identity"], "gateway embodiment identity")
        self.capabilities = {item["family"]: item for item in selection["selected_capabilities"]}
        self.channel_by_name = {item["name"]: item for item in self.embodiment["channels"]}
        self.mode = mode
        self.next_sequence = 0
        self.previous_audit_hash = "0" * 64
        self.pending: dict[str, Any] | None = None
        self.latched = False
        self.hazards: list[str] = []

    def _audit(self, event: Mapping[str, Any]) -> str:
        audit_hash = identity({"previous_audit_hash": self.previous_audit_hash, **event})
        self.previous_audit_hash = audit_hash
        return audit_hash

    def _hold(self, sequence: int, now_s: float, hazards: list[str], latched: bool) -> dict[str, Any]:
        previous = self.previous_audit_hash
        audit_hash = self._audit({"event": "hold", "sequence": sequence, "timestamp_s": now_s, "hazards": hazards, "latched": latched})
        core = {
            "schema": "worldmodel.variable-typed-gateway-decision.v1", "protocol_identity": self.manifest["protocol_identity"],
            "manifest_identity": self.manifest["manifest_identity"], "embodiment_identity": self.embodiment["embodiment_identity"],
            "selection_identity": self.selection["selection_identity"], "session_id": self.selection["session_id"],
            "sequence": sequence, "decision_id": f"{self.selection['session_id']}:decision:{sequence}",
            "command_family": "hold", "channels": [], "unit": "dimensionless", "values": [],
            "permitted": not latched, "latched": latched, "hazards": hazards,
            "previous_audit_hash": previous,
            "audit_hash": audit_hash, "virtual_dispatch_authorized": False,
            "physical_execution_authorized": False,
        }
        return {**core, "decision_digest": identity(core)}

    def _validate_state(self, state: Any, now_s: float, sequence: int) -> None:
        fields = {"schema", "protocol_identity", "manifest_identity", "embodiment_id", "embodiment_identity", "selection_identity", "session_id", "sequence", "timestamp_s", "channel_names", "channel_kinds", "position_si", "velocity_si", "effort_si", "source_vendor_id", "source_configuration_identity", "source_payload_digest", "physical_execution_authorized", "state_identity"}
        require(isinstance(state, dict) and set(state) == fields, "gateway state fields")
        require(state["schema"] == "worldmodel.variable-canonical-robot-state.v1" and state["protocol_identity"] == self.manifest["protocol_identity"], "gateway state schema")
        require(state["manifest_identity"] == self.manifest["manifest_identity"] and state["embodiment_identity"] == self.embodiment["embodiment_identity"] and state["selection_identity"] == self.selection["selection_identity"] and state["session_id"] == self.selection["session_id"], "gateway state lifecycle")
        require(state["embodiment_id"] == self.selection["embodiment_id"] and state["physical_execution_authorized"] is False, "gateway state authority")
        require(state["state_identity"] == identity({key: value for key, value in state.items() if key != "state_identity"}), "gateway state identity")
        require(state["sequence"] == sequence and finite(state["timestamp_s"]), "gateway state sequence")
        age = now_s - float(state["timestamp_s"])
        require(age >= -float(self.manifest["timing"]["maximum_future_lead_s"]) and age <= float(self.manifest["timing"]["maximum_age_s"]), "gateway state freshness")
        names = self.embodiment["canonical_channel_order"]
        require(state["channel_names"] == names and state["channel_kinds"] == [self.channel_by_name[name]["kind"] for name in names], "gateway state channels")
        for field, bound_field in (("position_si", "position_abs_max"), ("velocity_si", "velocity_abs_max"), ("effort_si", "effort_abs_max")):
            values = state[field]
            require(isinstance(values, list) and len(values) == len(names) and all(finite(value) for value in values), f"gateway state {field}")
            require(all(abs(float(value)) <= float(self.channel_by_name[name][bound_field]) for value, name in zip(values, names)), f"gateway state bound:{field}")

    def _validate_proposal(self, proposal: Any, state: Mapping[str, Any], sequence: int) -> Mapping[str, Any]:
        fields = {"schema", "protocol_identity", "manifest_identity", "embodiment_identity", "selection_identity", "session_id", "sequence", "state_sequence", "state_identity", "family", "channels", "unit", "values", "analysis_only", "physical_execution_authorized", "proposal_digest"}
        require(isinstance(proposal, dict) and set(proposal) == fields, "gateway proposal fields")
        require(proposal["schema"] == "worldmodel.typed-action-proposal.v1" and proposal["protocol_identity"] == self.manifest["protocol_identity"], "gateway proposal schema")
        require(proposal["manifest_identity"] == self.manifest["manifest_identity"] and proposal["embodiment_identity"] == self.embodiment["embodiment_identity"] and proposal["selection_identity"] == self.selection["selection_identity"] and proposal["session_id"] == self.selection["session_id"], "gateway proposal lifecycle")
        require(proposal["sequence"] == sequence and proposal["state_sequence"] == state["sequence"] and proposal["state_identity"] == state["state_identity"], "gateway proposal state binding")
        require(proposal["analysis_only"] is True and proposal["physical_execution_authorized"] is False, "gateway proposal authority")
        require(proposal["proposal_digest"] == identity({key: value for key, value in proposal.items() if key != "proposal_digest"}), "gateway proposal digest")
        family = proposal["family"]
        require(family in self.capabilities, "gateway proposal family")
        capability = self.capabilities[family]
        require(proposal["channels"] == capability["channels"] and proposal["unit"] == capability["unit"], "gateway proposal semantics")
        values = proposal["values"]
        require(isinstance(values, list) and len(values) == capability["dimension"] and all(finite(value) for value in values), "gateway proposal values")
        require(all(abs(float(value)) <= float(bound) for value, bound in zip(values, capability["absolute_bounds"])), "gateway proposal bounds")
        return capability

    def cycle(self, state: Any, proposal: Any, now_s: Any) -> dict[str, Any]:
        require(finite(now_s), "gateway now")
        now = float(now_s)
        sequence = self.next_sequence
        if self.latched:
            return self._hold(sequence, now, list(self.hazards), True)
        if self.pending is not None:
            self.latched = True
            self.hazards = ["previous_command_incomplete"]
            return self._hold(sequence, now, list(self.hazards), True)
        try:
            require(now <= float(self.selection["expires_at_s"]), "gateway selection expired")
            self._validate_state(state, now, sequence)
            capability = self._validate_proposal(proposal, state, sequence)
        except (ValueError, TypeError, KeyError) as error:
            self.latched = True
            self.hazards = [str(error)]
            return self._hold(sequence, now, list(self.hazards), True)
        if self.mode == "shadow":
            decision = self._hold(sequence, now, [], False)
            self.next_sequence += 1
            return decision
        previous = self.previous_audit_hash
        audit_hash = self._audit({"event": "typed_decision", "sequence": sequence, "timestamp_s": now, "family": proposal["family"], "channels": proposal["channels"], "unit": proposal["unit"], "values": proposal["values"], "state_identity": state["state_identity"]})
        core = {
            "schema": "worldmodel.variable-typed-gateway-decision.v1", "protocol_identity": self.manifest["protocol_identity"],
            "manifest_identity": self.manifest["manifest_identity"], "embodiment_identity": self.embodiment["embodiment_identity"],
            "selection_identity": self.selection["selection_identity"], "session_id": self.selection["session_id"],
            "sequence": sequence, "decision_id": f"{self.selection['session_id']}:decision:{sequence}",
            "command_family": proposal["family"], "channels": list(capability["channels"]), "unit": capability["unit"],
            "values": list(proposal["values"]), "permitted": True, "latched": False, "hazards": [],
            "previous_audit_hash": previous, "audit_hash": audit_hash,
            "virtual_dispatch_authorized": True, "physical_execution_authorized": False,
        }
        decision = {**core, "decision_digest": identity(core)}
        self.pending = {"decision": decision, "acknowledged": False, "command_digest": None, "issued_at_s": now}
        return decision

    def acknowledge(self, frame: Any, now_s: Any) -> dict[str, Any]:
        require(finite(now_s), "gateway acknowledgement now")
        fields = {"schema", "selection_identity", "session_id", "sequence", "decision_id", "decision_digest", "command_digest", "accepted", "physical_execution_authorized", "payload_digest"}
        try:
            require(not self.latched and self.pending is not None and not self.pending["acknowledged"], "gateway acknowledgement lifecycle")
            require(isinstance(frame, dict) and set(frame) == fields, "gateway acknowledgement fields")
            require(frame["schema"] == "worldmodel.variable-command-acknowledgement.v1" and frame["selection_identity"] == self.selection["selection_identity"] and frame["session_id"] == self.selection["session_id"], "gateway acknowledgement identity")
            decision = self.pending["decision"]
            require(frame["sequence"] == decision["sequence"] and frame["decision_id"] == decision["decision_id"] and frame["decision_digest"] == decision["decision_digest"], "gateway acknowledgement decision")
            require(frame["accepted"] is True and frame["physical_execution_authorized"] is False, "gateway acknowledgement authority")
            require(isinstance(frame["command_digest"], str) and len(frame["command_digest"]) == 64, "gateway acknowledgement command")
            require(frame["payload_digest"] == identity({key: value for key, value in frame.items() if key != "payload_digest"}), "gateway acknowledgement digest")
        except (ValueError, TypeError, KeyError) as error:
            self.latched = True
            self.hazards = [str(error)]
            return {"status": "refused", "latched": True, "hazards": self.hazards, "physical_execution_authorized": False}
        self.pending["acknowledged"] = True
        self.pending["command_digest"] = frame["command_digest"]
        return {"status": "accepted", "latched": False, "physical_execution_authorized": False}

    def outcome(self, frame: Any, now_s: Any) -> dict[str, Any]:
        require(finite(now_s), "gateway outcome now")
        fields = {"schema", "selection_identity", "session_id", "sequence", "decision_id", "command_digest", "family", "channels", "unit", "realized_values", "physical_execution_authorized", "payload_digest"}
        try:
            require(not self.latched and self.pending is not None and self.pending["acknowledged"], "gateway outcome lifecycle")
            require(isinstance(frame, dict) and set(frame) == fields, "gateway outcome fields")
            decision = self.pending["decision"]
            require(frame["schema"] == "worldmodel.variable-command-outcome.v1" and frame["selection_identity"] == self.selection["selection_identity"] and frame["session_id"] == self.selection["session_id"], "gateway outcome identity")
            require(frame["sequence"] == decision["sequence"] and frame["decision_id"] == decision["decision_id"] and frame["command_digest"] == self.pending["command_digest"], "gateway outcome decision")
            require(frame["family"] == decision["command_family"] and frame["channels"] == decision["channels"] and frame["unit"] == decision["unit"], "gateway outcome semantics")
            require(isinstance(frame["realized_values"], list) and len(frame["realized_values"]) == len(decision["values"]) and all(finite(value) for value in frame["realized_values"]), "gateway outcome values")
            capability = self.capabilities[frame["family"]]
            require(all(abs(float(value)) <= float(bound) for value, bound in zip(frame["realized_values"], capability["absolute_bounds"])), "gateway outcome bounds")
            require(frame["physical_execution_authorized"] is False and frame["payload_digest"] == identity({key: value for key, value in frame.items() if key != "payload_digest"}), "gateway outcome integrity")
        except (ValueError, TypeError, KeyError) as error:
            self.latched = True
            self.hazards = [str(error)]
            return {"status": "refused", "latched": True, "hazards": self.hazards, "physical_execution_authorized": False}
        self._audit({"event": "outcome", "sequence": decision["sequence"], "timestamp_s": float(now_s), "payload_digest": frame["payload_digest"]})
        self.pending = None
        self.next_sequence += 1
        return {"status": "accepted", "latched": False, "audit_hash": self.previous_audit_hash, "physical_execution_authorized": False}

    def watchdog(self, now_s: Any) -> dict[str, Any]:
        require(finite(now_s), "gateway watchdog now")
        if self.pending is not None:
            timeout = float(self.manifest["timing"]["process_timeout_s"])
            if float(now_s) - float(self.pending["issued_at_s"]) > timeout:
                self.latched = True
                self.hazards = ["missing_outcome" if self.pending["acknowledged"] else "missing_acknowledgement"]
        return {"latched": self.latched, "hazards": list(self.hazards), "command_family": "hold" if self.latched else "none", "virtual_dispatch_authorized": False, "physical_execution_authorized": False}

    def external_fault(self, source: Any, fault: Any, now_s: Any) -> dict[str, Any]:
        require(finite(now_s), "gateway fault now")
        sources = {"compiler", "negotiator", "adapter", "device", "transport", "reasoner"}
        faults = {"crash", "hang", "timeout", "malformed_output", "oversized_output", "nonfinite_output", "replay"}
        source_name = str(source)
        fault_name = str(fault)
        hazard = f"{source_name}_{'hang' if fault_name == 'timeout' else fault_name}" if source_name in sources and fault_name in faults else "invalid_external_fault_report"
        self.latched = True
        self.hazards = [hazard]
        return self._hold(self.next_sequence, float(now_s), list(self.hazards), True)


def respond(value: Mapping[str, Any]) -> None:
    sys.stdout.write(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--selection", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=("shadow", "virtual_active"))
    args = parser.parse_args()
    try:
        gateway = Gateway(json.loads(args.manifest.read_text(encoding="utf-8")), json.loads(args.selection.read_text(encoding="utf-8")), args.mode)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        respond({"status": "fatal", "error": str(error), "physical_execution_authorized": False})
        return 2
    for raw in sys.stdin.buffer:
        try:
            require(len(raw) <= int(gateway.manifest["timing"]["maximum_output_bytes"]), "gateway oversized request")
            request = json.loads(raw)
            require(isinstance(request, dict), "gateway request")
            op = request.get("op")
            if op == "cycle":
                require(set(request) == {"op", "state", "proposal", "now_s"}, "gateway cycle operation")
                respond({"status": "decision", "decision": gateway.cycle(request["state"], request["proposal"], request["now_s"]), "physical_execution_authorized": False})
            elif op == "acknowledge":
                require(set(request) == {"op", "frame", "now_s"}, "gateway acknowledge operation")
                respond(gateway.acknowledge(request["frame"], request["now_s"]))
            elif op == "outcome":
                require(set(request) == {"op", "frame", "now_s"}, "gateway outcome operation")
                respond(gateway.outcome(request["frame"], request["now_s"]))
            elif op == "watchdog":
                require(set(request) == {"op", "now_s"}, "gateway watchdog operation")
                respond(gateway.watchdog(request["now_s"]))
            elif op == "external_fault":
                require(set(request) == {"op", "source", "fault", "now_s"}, "gateway fault operation")
                respond(gateway.external_fault(request["source"], request["fault"], request["now_s"]))
            elif op == "shutdown":
                require(set(request) == {"op"}, "gateway shutdown operation")
                respond({"status": "closed", "physical_execution_authorized": False})
                return 0
            else:
                raise ValueError("unsupported operation")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
            respond({"status": "refused", "error": str(error), "physical_execution_authorized": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
