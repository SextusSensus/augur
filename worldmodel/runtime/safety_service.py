"""JSON-lines process boundary for the deterministic safety supervisor."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.safety import SafetyCommand, SafetyEnvelope, SafetyObservation, SafetySupervisor


def main() -> int:
    supervisor: SafetySupervisor | None = None
    for line in sys.stdin:
        try:
            request = json.loads(line)
            operation = request.get("op")
            if operation == "initialize":
                supervisor = SafetySupervisor(SafetyEnvelope.from_dict(request["envelope"]))
                response = {"status": "ready", "envelope_digest": supervisor.envelope.digest}
            elif operation in {"evaluate", "reset"}:
                if supervisor is None:
                    raise ContractValidationError("safety service is not initialized")
                observation = SafetyObservation.from_dict(request["observation"])
                command = SafetyCommand.from_dict(request["command"])
                decision = supervisor.evaluate(observation, command) if operation == "evaluate" else supervisor.reset(observation, command, request.get("nonce", ""))
                response = {"status": "ok", "decision": decision.to_dict()}
            elif operation == "audit":
                if supervisor is None:
                    raise ContractValidationError("safety service is not initialized")
                response = {"status": "ok", "audit": supervisor.audit}
            elif operation == "shutdown":
                print(json.dumps({"status": "stopped"}, sort_keys=True), flush=True)
                return 0
            else:
                raise ContractValidationError("unsupported safety service operation")
        except (KeyError, TypeError, ValueError, ContractValidationError, json.JSONDecodeError) as exc:
            response = {"status": "refused", "error": str(exc)}
        print(json.dumps(response, sort_keys=True, allow_nan=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
