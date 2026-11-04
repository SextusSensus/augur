"""Build a pose-grounded Spatial request from a Nerfstudio transforms file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("transforms", type=Path)
    parser.add_argument("job_id")
    parser.add_argument("--frames", nargs="+", type=int, required=True)
    args = parser.parse_args()

    data = json.loads(args.transforms.read_text(encoding="utf-8"))
    by_name = {Path(frame["file_path"]).name: frame for frame in data["frames"]}
    convention = np.diag([1.0, -1.0, -1.0, 1.0])
    extrinsics = []
    image_urls = []
    for frame_number in args.frames:
        name = f"frame_{frame_number:05d}.png"
        c2w_opengl = np.asarray(by_name[name]["transform_matrix"], dtype=np.float64)
        c2w_opencv = c2w_opengl @ convention
        extrinsics.append(np.linalg.inv(c2w_opencv).tolist())
        image_urls.append(
            "https://huggingface.co/datasets/nerfstudioteam/datasets/resolve/main/poster/images/" + name
        )

    intrinsic = [
        [float(data["fl_x"]), 0.0, float(data["cx"])],
        [0.0, float(data["fl_y"]), float(data["cy"])],
        [0.0, 0.0, 1.0],
    ]
    request = {
        "task": "pose_grounded_reconstruction",
        "job_id": args.job_id,
        "image_urls": image_urls,
        "confidence_percentile": 55.0,
        "max_points": 1_000_000,
        "optimize_gaussians": True,
        "optimization_steps": 1600,
        "extrinsics": extrinsics,
        "intrinsics": [intrinsic for _ in image_urls],
        "pose_source": "nerfstudio_colmap",
    }
    print(json.dumps(request, separators=(",", ":")))


if __name__ == "__main__":
    main()
