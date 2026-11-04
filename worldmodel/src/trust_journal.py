"""Hash-chained trust-state journal with threshold-witnessed restart recovery."""
from __future__ import annotations

import hashlib
from typing import Mapping, Sequence

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

ZERO_HASH = "0" * 64


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _state_hash(state: Mapping) -> str:
    return hashlib.sha256(canonical(state)).hexdigest()


def _entry_hash(entry_without_hash: Mapping) -> str:
    return hashlib.sha256(canonical(entry_without_hash)).hexdigest()


def make_entry(journal_id: str, state: Mapping, previous_entry: Mapping | None = None) -> dict:
    if not isinstance(journal_id, str) or not journal_id or not isinstance(state, Mapping):
        raise ContractValidationError("journal identity or trust state differs")
    epoch = state.get("epoch")
    if isinstance(epoch, bool) or not isinstance(epoch, int) or epoch < 0:
        raise ContractValidationError("trust state epoch differs")
    if previous_entry is None:
        sequence, previous_hash = 0, ZERO_HASH
    else:
        if not isinstance(previous_entry, Mapping) or not _hex(previous_entry.get("entry_hash"), 64):
            raise ContractValidationError("previous journal entry differs")
        if epoch != previous_entry.get("epoch") + 1:
            raise ContractValidationError("journal epoch is nonconsecutive")
        sequence, previous_hash = previous_entry.get("sequence") + 1, previous_entry["entry_hash"]
    body = {"schema_version": "worldmodel-trust-journal-entry/1.0", "journal_id": journal_id, "sequence": sequence, "epoch": epoch, "previous_entry_hash": previous_hash, "state_hash": _state_hash(state), "state": dict(state)}
    return {**body, "entry_hash": _entry_hash(body)}


def verify_journal(entries: Sequence[Mapping], journal_id: str, pinned_genesis_state_hash: str) -> dict:
    fields = {"schema_version", "journal_id", "sequence", "epoch", "previous_entry_hash", "state_hash", "state", "entry_hash"}
    if not isinstance(entries, Sequence) or isinstance(entries, (str, bytes)) or not entries or not _hex(pinned_genesis_state_hash, 64):
        raise ContractValidationError("journal or genesis pin differs")
    previous = None
    for index, entry in enumerate(entries):
        if not isinstance(entry, Mapping) or set(entry) != fields or entry.get("schema_version") != "worldmodel-trust-journal-entry/1.0" or entry.get("journal_id") != journal_id or isinstance(entry.get("sequence"), bool) or not isinstance(entry.get("sequence"), int) or entry.get("sequence") != index or isinstance(entry.get("epoch"), bool) or not isinstance(entry.get("epoch"), int):
            raise ContractValidationError("journal entry fields or sequence differ")
        if not isinstance(entry["state"], Mapping) or entry["epoch"] != entry["state"].get("epoch") or entry["state_hash"] != _state_hash(entry["state"]):
            raise ContractValidationError("journal state binding differs")
        body = {key: entry[key] for key in fields - {"entry_hash"}}
        if entry["entry_hash"] != _entry_hash(body):
            raise ContractValidationError("journal entry hash differs")
        if previous is None:
            if entry["previous_entry_hash"] != ZERO_HASH or entry["state_hash"] != pinned_genesis_state_hash:
                raise ContractValidationError("journal genesis differs from pin")
        elif entry["previous_entry_hash"] != previous["entry_hash"] or entry["epoch"] != previous["epoch"] + 1:
            raise ContractValidationError("journal link or epoch differs")
        previous = entry
    return {"entries_verified": len(entries), "head": previous}


def recover_witnessed_state(entries: Sequence[Mapping], journal_id: str, pinned_genesis_state_hash: str, checkpoint: Mapping, signatures: Mapping, witness_registry: Mapping, minimum_witnesses: int = 2) -> dict:
    verified = verify_journal(entries, journal_id, pinned_genesis_state_hash)
    head = verified["head"]
    checkpoint_fields = {"schema_version", "journal_id", "epoch", "head_entry_hash", "head_state_hash", "witnessed_at"}
    if not isinstance(checkpoint, Mapping) or set(checkpoint) != checkpoint_fields or checkpoint.get("schema_version") != "worldmodel-trust-journal-checkpoint/1.0" or checkpoint.get("journal_id") != journal_id:
        raise ContractValidationError("witness checkpoint fields differ")
    if checkpoint["epoch"] != head["epoch"] or checkpoint["head_entry_hash"] != head["entry_hash"] or checkpoint["head_state_hash"] != head["state_hash"]:
        raise ContractValidationError("witness checkpoint does not bind journal head")
    if isinstance(checkpoint["witnessed_at"], bool) or not isinstance(checkpoint["witnessed_at"], int) or not isinstance(minimum_witnesses, int) or isinstance(minimum_witnesses, bool) or minimum_witnesses < 2:
        raise ContractValidationError("witness policy differs")
    if not isinstance(witness_registry, Mapping) or len(witness_registry) != 3 or len(set(witness_registry.values())) != 3 or any(not isinstance(k, str) or not k or not _hex(v, 64) for k, v in witness_registry.items()):
        raise ContractValidationError("witness registry differs")
    if not isinstance(signatures, Mapping) or len(signatures) < minimum_witnesses or any(entity not in witness_registry for entity in signatures):
        raise ContractValidationError("witness quorum differs")
    payload = canonical(checkpoint)
    for entity, signature in signatures.items():
        if not _hex(signature, 128):
            raise ContractValidationError("witness signature encoding differs")
        try:
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(witness_registry[entity])).verify(bytes.fromhex(signature), payload)
        except (InvalidSignature, ValueError) as exc:
            raise ContractValidationError("witness signature verification failed") from exc
    return {"schema_version": "worldmodel-recovered-trust-state/1.0", "journal_id": journal_id, "epoch": head["epoch"], "head_entry_hash": head["entry_hash"], "witnesses_verified": len(signatures), "state": dict(head["state"]), "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False}}


__all__ = ["make_entry", "verify_journal", "recover_witnessed_state"]
