"""Convert an Inria/gsplat PLY into the 32-byte web .splat layout."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from plyfile import PlyData


def convert(source: Path, destination: Path) -> int:
    vertices = PlyData.read(source)["vertex"]
    output = np.zeros(len(vertices), dtype=np.dtype([
        ("position", "<f4", (3,)),
        ("scale", "<f4", (3,)),
        ("color", "u1", (4,)),
        ("rotation", "u1", (4,)),
    ]))
    output["position"] = np.column_stack((vertices["x"], vertices["y"], vertices["z"]))
    output["scale"] = np.exp(np.column_stack((vertices["scale_0"], vertices["scale_1"], vertices["scale_2"])))
    dc = np.column_stack((vertices["f_dc_0"], vertices["f_dc_1"], vertices["f_dc_2"]))
    output["color"][:, :3] = np.clip((0.5 + 0.28209479177387814 * dc) * 255, 0, 255).astype(np.uint8)
    output["color"][:, 3] = np.clip((1 / (1 + np.exp(-vertices["opacity"]))) * 255, 0, 255).astype(np.uint8)
    rotation = np.column_stack((vertices["rot_0"], vertices["rot_1"], vertices["rot_2"], vertices["rot_3"]))
    rotation /= np.maximum(np.linalg.norm(rotation, axis=1, keepdims=True), 1e-8)
    output["rotation"] = np.clip(rotation * 128 + 128, 0, 255).astype(np.uint8)
    destination.parent.mkdir(parents=True, exist_ok=True)
    output.tofile(destination)
    return len(vertices)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(convert(args.source, args.destination))
