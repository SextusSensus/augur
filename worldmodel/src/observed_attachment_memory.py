"""Atomic persistent-memory transactions for observed grasp relations."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import re
from typing import Any, Mapping

from .contracts import ContractValidationError
from .force_aware_attachment_gate import reconcile_attachment_observation


def _canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _identifier(value: Any, label: str, length: int = 64) -> str:
    if not isinstance(value, str) or not re.fullmatch(rf"[0-9a-f]{{{length}}}", value):
        raise ContractValidationError(f"{label} invalid")
    return value


class ObservedAttachmentMemory:
    """Revisioned relation memory that admits observations, never proposals."""

    def __init__(self, initial_observation: Mapping[str, Any]) -> None:
        fields = {"schema_version", "observation_id", "tick", "robot_id", "object_id", "relation"}
        if not isinstance(initial_observation, Mapping) or set(initial_observation) != fields:
            raise ContractValidationError("initial relation observation fields differ")
        if initial_observation["schema_version"] != "worldmodel-observed-relation-memory-seed/1.0":
            raise ContractValidationError("initial relation observation schema differs")
        _identifier(initial_observation["observation_id"], "initial observation ID")
        if (
            not isinstance(initial_observation["tick"], int)
            or isinstance(initial_observation["tick"], bool)
            or initial_observation["tick"] < 0
            or initial_observation["relation"] != "source_support"
            or any(not isinstance(initial_observation[key], str) or not initial_observation[key] for key in ("robot_id", "object_id"))
        ):
            raise ContractValidationError("initial relation observation invalid")
        self.state = {
            "schema_version": "worldmodel-observed-attachment-memory/1.0",
            "robot_id": initial_observation["robot_id"],
            "object_id": initial_observation["object_id"],
            "relation": "source_support",
            "observed_tick": initial_observation["tick"],
            "observation_id": initial_observation["observation_id"],
            "retry_close": False,
            "last_reconciliation_id": None,
        }
        self.revision = 0
        self.events: list[dict[str, Any]] = []
        self.chain_head = "0" * 64
        self._used_reconciliations: set[str] = set()

    def snapshot(self) -> dict[str, Any]:
        return {
            "revision": self.revision,
            "state": deepcopy(self.state),
            "chain_head": self.chain_head,
            "events": deepcopy(self.events),
        }

    def apply_reconciliation(
        self,
        *,
        proposal: Mapping[str, Any],
        next_observation: Mapping[str, Any],
        reconciliation: Mapping[str, Any],
        base_revision: int,
    ) -> dict[str, Any]:
        before = _canonical(self.snapshot())
        if not isinstance(base_revision, int) or isinstance(base_revision, bool) or base_revision != self.revision:
            raise ContractValidationError("attachment memory revision is stale or conflicting")
        expected = reconcile_attachment_observation(proposal, next_observation)
        if not isinstance(reconciliation, Mapping) or dict(reconciliation) != expected:
            raise ContractValidationError("attachment reconciliation differs from independently derived result")
        reconciliation_id = _identifier(reconciliation.get("reconciliation_id"), "reconciliation ID", 16)
        if reconciliation_id in self._used_reconciliations:
            raise ContractValidationError("attachment reconciliation is duplicated")
        if (
            proposal.get("robot_id") != self.state["robot_id"]
            or proposal.get("object_id") != self.state["object_id"]
            or proposal.get("prior_relation") != self.state["relation"]
            or next_observation.get("tick", -1) <= self.state["observed_tick"]
        ):
            raise ContractValidationError("attachment memory entity, relation, or time lineage differs")
        if reconciliation["status"] == "quarantined_unjustified_attachment":
            receipt_body = {
                "schema_version": "worldmodel-attachment-memory-receipt/1.0",
                "status": "quarantined_without_memory_mutation",
                "reconciliation_id": reconciliation_id,
                "base_revision": base_revision,
                "result_revision": base_revision,
                "memory_committed": False,
                "state_unchanged": True,
                "authority": {"hardware_approved": False, "execution_authorized": False},
            }
            if _canonical(self.snapshot()) != before:
                raise RuntimeError("quarantine mutated attachment memory")
            return {**receipt_body, "receipt_id": _digest(receipt_body)[:16]}
        relation = reconciliation.get("accepted_relation")
        if relation not in {"source_support", "attachment"}:
            raise ContractValidationError("reconciliation has no admissible observed relation")
        changes = {
            "relation": relation,
            "observed_tick": next_observation["tick"],
            "observation_id": next_observation["observation_id"],
            "retry_close": bool(reconciliation["retry_close"]),
            "last_reconciliation_id": reconciliation_id,
        }
        event = {
            "sequence": len(self.events),
            "event_kind": "observed_attachment_reconciliation",
            "reconciliation_id": reconciliation_id,
            "proposal_id": reconciliation["proposal_id"],
            "observation_id": next_observation["observation_id"],
            "base_revision": self.revision,
            "result_revision": self.revision + 1,
            "changes": changes,
            "prediction_committed": False,
            "previous_hash": self.chain_head,
        }
        event_hash = _digest(event)
        event["event_hash"] = event_hash
        updated = deepcopy(self.state)
        updated.update(changes)
        self.state = updated
        self.revision += 1
        self.events.append(event)
        self.chain_head = event_hash
        self._used_reconciliations.add(reconciliation_id)
        receipt_body = {
            "schema_version": "worldmodel-attachment-memory-receipt/1.0",
            "status": "observed_relation_committed",
            "reconciliation_id": reconciliation_id,
            "base_revision": base_revision,
            "result_revision": self.revision,
            "event_hash": event_hash,
            "memory_committed": True,
            "prediction_committed": False,
            "authority": {"hardware_approved": False, "execution_authorized": False},
        }
        return {**receipt_body, "state": deepcopy(self.state), "receipt_id": _digest(receipt_body)[:16]}

    def verify(self) -> bool:
        previous = "0" * 64
        for index, stored in enumerate(self.events):
            event = deepcopy(stored)
            event_hash = event.pop("event_hash", None)
            if (
                event.get("sequence") != index
                or event.get("base_revision") != index
                or event.get("result_revision") != index + 1
                or event.get("previous_hash") != previous
                or event.get("prediction_committed") is not False
                or _digest(event) != event_hash
            ):
                return False
            previous = event_hash
        return previous == self.chain_head and self.revision == len(self.events)


__all__ = ["ObservedAttachmentMemory"]
