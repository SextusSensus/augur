from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any


class TypedMultiEmbodimentProviderError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TypedMultiEmbodimentProvider:
    def __init__(self, package_root: Path):
        try:
            import numpy as np
            import torch
            from safetensors.torch import load_file
            from typed_token_dynamics import build_typed_token_dynamics
        except ImportError as error:
            raise TypedMultiEmbodimentProviderError("NumPy, PyTorch, SafeTensors, and bundled model source are required") from error
        self.np, self.torch = np, torch
        self.root = Path(package_root).resolve()
        manifest_path = self.root / "manifest.json"
        try:
            self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise TypedMultiEmbodimentProviderError("provider manifest is invalid") from error
        if self.manifest.get("schema") != "worldmodel.round661.typed-multiembodiment-provider.v1":
            raise TypedMultiEmbodimentProviderError("provider manifest schema differs")
        unsigned = dict(self.manifest)
        receipt = unsigned.pop("provider_receipt_id", None)
        canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if receipt != hashlib.sha256(canonical).hexdigest():
            raise TypedMultiEmbodimentProviderError("provider manifest receipt differs")
        for name, row in self.manifest["artifacts"].items():
            path = self.root / row["file"]
            if not path.is_file() or _sha(path) != row["sha256"] or path.stat().st_size != row["bytes"]:
                raise TypedMultiEmbodimentProviderError(f"provider artifact differs: {name}")
        self.models: dict[str, Any] = {}
        for embodiment, contract in self.manifest["embodiments"].items():
            model = build_typed_token_dynamics(state_only=False).cpu()
            model.load_state_dict(load_file(str(self.root / contract["checkpoint_file"]), device="cpu"), strict=True)
            model.eval()
            self.models[embodiment] = model
        self.descriptors = {
            name: np.asarray(contract["input_descriptor"], dtype=np.int16)
            for name, contract in self.manifest["embodiments"].items()
        }

    def predict(self, request: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(request, dict) or request.get("schema") != "worldmodel.typed-dynamics-request.v1":
            raise TypedMultiEmbodimentProviderError("request schema differs")
        embodiment = request.get("embodiment")
        if embodiment not in self.manifest["embodiments"]:
            raise TypedMultiEmbodimentProviderError("unsupported embodiment")
        contract = self.manifest["embodiments"][embodiment]
        state, action = request.get("state"), request.get("action")
        if not isinstance(state, list) or not isinstance(action, list) or len(state) != contract["state_dimension"] or len(action) != contract["action_dimension"]:
            raise TypedMultiEmbodimentProviderError("state/action dimension differs")
        if not all(isinstance(value, (int, float)) and math.isfinite(float(value)) for value in state + action):
            raise TypedMultiEmbodimentProviderError("state/action must be finite numeric values")
        values = self.np.zeros((1, 28), dtype=self.np.float32)
        values[0, : len(state)] = self.np.asarray(state, dtype=self.np.float32)
        values[0, 14:14 + len(action)] = self.np.asarray(action, dtype=self.np.float32)
        centers = self.np.asarray(contract["input_center"], dtype=self.np.float64)
        scales = self.np.asarray(contract["input_scale"], dtype=self.np.float64)
        normalized = ((values.astype(self.np.float64) - centers) / scales).astype(self.np.float32)
        descriptor = self.torch.from_numpy(self.descriptors[embodiment])
        with self.torch.inference_mode():
            output = self.models[embodiment](self.torch.from_numpy(normalized), descriptor)[0].cpu().numpy().astype(self.np.float64)
        target_scale = self.np.asarray(contract["target_scale"], dtype=self.np.float64)
        residual = (output[: len(target_scale)] * target_scale).tolist()
        return {
            "schema": "worldmodel.typed-dynamics-response.v1",
            "embodiment": embodiment,
            "residual": residual,
            "state_semantics": contract["state_semantics"],
            "action_semantics": contract["action_semantics"],
            "uncertainty": contract["uncertainty"],
            "evaluation_status": contract["evaluation_status"],
            "proposal_only": True,
            "dispatch_authorized": False,
            "physical_execution_authorized": False,
            "provider_receipt_id": self.manifest["provider_receipt_id"],
        }


__all__ = ["TypedMultiEmbodimentProvider", "TypedMultiEmbodimentProviderError"]
