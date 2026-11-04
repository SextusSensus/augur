"""Repair WorldGen PLY opacity for standard browser 3DGS viewers."""

import argparse
from pathlib import Path

import numpy as np
from plyfile import PlyData, PlyElement


def repair(source: Path, destination: Path, threshold: float) -> tuple[int, int]:
    ply = PlyData.read(source)
    vertices = ply["vertex"].data
    alpha = np.asarray(vertices["opacity"], dtype=np.float32)
    keep = np.isfinite(alpha) & (alpha >= threshold)
    repaired = vertices[keep].copy()
    clipped = np.clip(alpha[keep], 1e-6, 1.0 - 1e-6)
    repaired["opacity"] = np.log(clipped / (1.0 - clipped))
    destination.parent.mkdir(parents=True, exist_ok=True)
    PlyData([PlyElement.describe(repaired, "vertex")], text=False).write(destination)
    return len(vertices), len(repaired)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--threshold", type=float, default=0.03)
    args = parser.parse_args()
    before, after = repair(args.source, args.destination, args.threshold)
    print(f"Repaired {args.destination}: {after:,}/{before:,} Gaussians retained")
