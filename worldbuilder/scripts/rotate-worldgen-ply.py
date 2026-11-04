"""Rotate an exported WorldGen PLY from OpenCV axes into Three.js axes."""

import argparse
from pathlib import Path

from plyfile import PlyData, PlyElement


def rotate(source: Path, destination: Path):
    ply = PlyData.read(source)
    vertices = ply["vertex"].data.copy()
    vertices["y"] *= -1
    vertices["z"] *= -1
    w = vertices["rot_0"].copy()
    x = vertices["rot_1"].copy()
    y = vertices["rot_2"].copy()
    z = vertices["rot_3"].copy()
    vertices["rot_0"] = -x
    vertices["rot_1"] = w
    vertices["rot_2"] = -z
    vertices["rot_3"] = y
    destination.parent.mkdir(parents=True, exist_ok=True)
    PlyData([PlyElement.describe(vertices, "vertex")], text=False).write(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    rotate(args.source, args.destination)
    print(args.destination)
