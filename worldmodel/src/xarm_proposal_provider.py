from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any


class XArmProposalProviderError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _wrap(value: float) -> float:
    return (value + math.pi) % (2.0 * math.pi) - math.pi


class XArmProposalProvider:
    """Offline xArm dynamics proposal provider; it has no actuation interface."""

    def __init__(self, package_root: Path):
        try:
            import numpy as np
            import torch
            from safetensors.torch import load_file
            from typed_token_dynamics import build_typed_token_dynamics
        except ImportError as error:
            raise XArmProposalProviderError(
                "NumPy, PyTorch, SafeTensors, and the bundled architecture are required"
            ) from error
        self.np, self.torch = np, torch
        self.root = Path(package_root).resolve()
        try:
            self.manifest = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise XArmProposalProviderError("provider manifest is invalid") from error
        if self.manifest.get("schema") != "worldmodel.round663.xarm-proposal-provider.v1":
            raise XArmProposalProviderError("provider manifest schema differs")
        unsigned = dict(self.manifest)
        receipt = unsigned.pop("provider_receipt_id", None)
        canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        if receipt != hashlib.sha256(canonical).hexdigest():
            raise XArmProposalProviderError("provider manifest receipt differs")
        for name, row in self.manifest.get("artifacts", {}).items():
            path = self.root / row["file"]
            if not path.is_file() or _sha(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
                raise XArmProposalProviderError(f"provider artifact differs: {name}")
        contract = self.manifest["embodiment"]
        self.descriptor = np.asarray(contract["input_descriptor"], dtype=np.int16)
        if self.descriptor.shape != (28, 8):
            raise XArmProposalProviderError("input descriptor differs")
        self.model = build_typed_token_dynamics(state_only=False).cpu()
        self.model.load_state_dict(load_file(str(self.root / contract["checkpoint_file"]), device="cpu"), strict=True)
        self.model.eval()

    def predict(self, request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, dict) or request.get("schema") != "worldmodel.xarm-dynamics-request.v1":
            raise XArmProposalProviderError("request schema differs")
        if request.get("embodiment_id") != "xarm_real_absolute_pose":
            raise XArmProposalProviderError("unsupported embodiment")
        state, action = request.get("state"), request.get("action")
        if not isinstance(state, list) or not isinstance(action, list) or len(state) != 6 or len(action) != 7:
            raise XArmProposalProviderError("state/action dimension differs")
        if not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)) for value in state + action):
            raise XArmProposalProviderError("state/action must contain finite numbers")
        if not 0.0 <= float(action[6]) <= 1.0:
            raise XArmProposalProviderError("gripper command must be within [0,1]")
        values = self.np.zeros((1, 28), dtype=self.np.float32)
        values[0, :6] = self.np.asarray(state, dtype=self.np.float32)
        values[0, 14:21] = self.np.asarray(action, dtype=self.np.float32)
        scales = self.np.asarray(self.manifest["embodiment"]["input_scale"], dtype=self.np.float64)
        normalized = (values.astype(self.np.float64) / scales).astype(self.np.float32)
        with self.torch.inference_mode():
            raw = self.model(self.torch.from_numpy(normalized), self.torch.from_numpy(self.descriptor))[0]
        residual = (raw[:6].cpu().numpy().astype(self.np.float64) * self.np.asarray(
            self.manifest["embodiment"]["target_scale"], dtype=self.np.float64
        )).tolist()
        predicted = [float(state[index]) + residual[index] for index in range(6)]
        predicted[3:] = [_wrap(value) for value in predicted[3:]]
        return {
            "schema": "worldmodel.xarm-dynamics-response.v1",
            "embodiment_id": "xarm_real_absolute_pose",
            "prediction_horizon_seconds": 0.3,
            "residual": residual,
            "predicted_pose": predicted,
            "state_semantics": self.manifest["embodiment"]["state_semantics"],
            "action_semantics": self.manifest["embodiment"]["action_semantics"],
            "uncertainty": self.manifest["embodiment"]["uncertainty"],
            "evaluation_status": "heldout_rejected_because_proportional_servo_was_better",
            "heldout_accepted": False,
            "proposal_only": True,
            "dispatch_authorized": False,
            "deployment_authorized": False,
            "physical_execution_authorized": False,
            "provider_receipt_id": self.manifest["provider_receipt_id"],
        }


__all__ = ["XArmProposalProvider", "XArmProposalProviderError"]
