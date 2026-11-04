"""Create a contact sheet of the exact six faces sent into WorldGen SHARP."""

import importlib.util
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
module_path = ROOT / "vendor/WorldGen/src/worldgen/utils/equirectangular.py"
spec = importlib.util.spec_from_file_location("worldgen_equirectangular", module_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

source = ROOT / "outputs/dd30e6e19c314446aebf0b18224c3b71-qwen360-preview.png"
image = Image.open(source).convert("RGB")
tensor = torch.from_numpy(np.asarray(image).copy()).float().permute(2, 0, 1) / 255.0
faces = module.extract_cubemap_from_equirectangular(tensor, 512)

sheet = Image.new("RGB", (1536, 1024), (20, 20, 20))
draw = ImageDraw.Draw(sheet)
for index, name in enumerate(module.CubemapFaces._fields):
    pixels = (getattr(faces, name).clamp(0, 1).permute(1, 2, 0).numpy() * 255).astype("uint8")
    face = Image.fromarray(pixels)
    x, y = (index % 3) * 512, (index // 3) * 512
    sheet.paste(face, (x, y))
    draw.rectangle((x + 8, y + 8, x + 116, y + 38), fill=(0, 0, 0))
    draw.text((x + 16, y + 15), name, fill=(255, 255, 255))

output = ROOT / "outputs/worldgen-cubemap-diagnostic.jpg"
sheet.save(output, quality=92)
print(output)
