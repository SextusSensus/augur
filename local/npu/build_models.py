"""Rebuild the NPU models in local/npu/models/ (run with the ryzen-ai-1.7.1 conda python).

  python local/npu/build_models.py --calib <folder or mentra zip with JPEGs> [--calib ...]

Writes, per model, the float ONNX and the Quark XINT8 (power-of-two, QDQ) ONNX that Ryzen AI 1.7.1
needs on a Phoenix NPU:
  seg_fp32.onnx / seg_int8.onnx  torchvision DeepLabV3-MobileNetV3-Large, COCO-with-VOC-labels
                                 weights (BSD-3-Clause). 1x3x360x640 in, 21x23x40 logits out
                                 (the final upsample runs on the CPU, see npu_service.py).
                                 int8 = XINT8 + AdaRound: ~26 min on a Ryzen 9 270.
  det_fp32.onnx / det_int8.onnx  YOLOX-S from Megvii's 0.1.1rc0 release (Apache-2.0, kept as
                                 yolox_s.onnx), cut to the part the NPU compiler takes: the Focus
                                 space-to-depth input (1x12x320x320) and the three raw head maps
                                 (1x85x80x80, 40x40, 20x20). The Ryzen AI 1.7.1 compiler aborts on
                                 the full graph ("invalid map<K, T> key") and then runs none of it
                                 on the NPU; the cut parts are cheap numpy (det_input, npu_service).
Needs torchvision 0.19.1 (pip install --no-deps torchvision==0.19.1 into the env).
"""
import argparse
import os
import random
import sys
import urllib.request
import zipfile
from pathlib import Path

import cv2
import numpy as np
import onnx
import onnx.utils
from PIL import Image

MODELS = Path(__file__).resolve().parent / "models"
YOLOX_URL = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx"
SEG_SIZE = (640, 360)  # width, height: the 1280x720 glasses frame halved
DET_SIZE = 640
MEAN, STD = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def seg_input(image: Image.Image) -> tuple[np.ndarray, tuple[int, int]]:
    """Normalised 1x3x360x640 tensor and the (width, height) it holds. Other aspects (a portrait
    540x960 iPhone frame) are letterboxed, padded bottom/right with the mean colour, not squashed.
    ponytail: a portrait frame uses 202x360 of the input; export a 360x640 model if that is too coarse."""
    scale = min(SEG_SIZE[0] / image.width, SEG_SIZE[1] / image.height)
    size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    x = cv2.resize(np.asarray(image.convert("RGB")), size, interpolation=cv2.INTER_AREA).astype(np.float32)
    canvas = np.zeros((SEG_SIZE[1], SEG_SIZE[0], 3), np.float32)  # 0 = the mean colour once normalised
    canvas[:size[1], :size[0]] = (x / 255.0 - MEAN) / STD
    return canvas.transpose(2, 0, 1)[None], size


def det_input(image: Image.Image) -> tuple[np.ndarray, float]:
    """YOLOX letterbox: scale to fit 640, pad bottom/right with 114, BGR, 0-255, no normalisation."""
    image = image.convert("RGB")
    scale = min(DET_SIZE / image.width, DET_SIZE / image.height)
    resized = cv2.resize(np.asarray(image), (round(image.width * scale), round(image.height * scale)),
                         interpolation=cv2.INTER_LINEAR)
    canvas = np.full((DET_SIZE, DET_SIZE, 3), 114, np.uint8)
    canvas[:resized.shape[0], :resized.shape[1]] = resized
    x = canvas[:, :, ::-1].transpose(2, 0, 1)[None].astype(np.float32)
    # YOLOX's Focus layer: top-left, bottom-left, top-right, bottom-right pixel phases on channels.
    return np.concatenate([x[..., ::2, ::2], x[..., 1::2, ::2], x[..., ::2, 1::2], x[..., 1::2, 1::2]], 1), scale


def export_seg(path: Path) -> None:
    import torch
    from torchvision.models.segmentation import DeepLabV3_MobileNet_V3_Large_Weights, deeplabv3_mobilenet_v3_large

    model = deeplabv3_mobilenet_v3_large(weights=DeepLabV3_MobileNet_V3_Large_Weights.COCO_WITH_VOC_LABELS_V1).eval()

    class Head(torch.nn.Module):  # backbone + classifier, without the final bilinear upsample
        def __init__(self):
            super().__init__()
            self.backbone, self.classifier = model.backbone, model.classifier

        def forward(self, x):
            return self.classifier(self.backbone(x)["out"])

    torch.onnx.export(Head().eval(), torch.zeros(1, 3, SEG_SIZE[1], SEG_SIZE[0]), path, input_names=["input"],
                      output_names=["logits"], opset_version=17)


def calibration_images(sources: list[str], limit: int) -> list[Image.Image]:
    """`limit` JPEGs drawn at random (seed 0) from the sources, decoded only once picked."""
    picks = []
    for source in map(Path, sources):
        if source.suffix.lower() == ".zip":
            with zipfile.ZipFile(source) as archive:
                picks += [(source, n) for n in archive.namelist() if n.lower().endswith(".jpg")]
        else:
            picks += [(p, None) for p in sorted(source.rglob("*.jpg"))]
    random.Random(0).shuffle(picks)
    images = []
    for path, member in picks[:limit]:
        if member is None:
            images.append(Image.open(path).convert("RGB"))
        else:
            with zipfile.ZipFile(path) as archive:
                images.append(Image.open(archive.open(member)).convert("RGB"))
    return images


class Reader:  # onnxruntime CalibrationDataReader protocol
    def __init__(self, name, arrays):
        self.items = iter([{name: a} for a in arrays])

    def get_next(self):
        return next(self.items, None)

    def rewind(self):
        pass


def quantize(fp32: Path, int8: Path, arrays: list[np.ndarray], config: str = "XINT8") -> None:
    from quark.onnx import ModelQuantizer, QConfig

    name = onnx.load(fp32).graph.input[0].name
    # XINT8 = int8 activations and weights with power-of-two scales: the Phoenix (X1) CNN target.
    ModelQuantizer(QConfig.get_default_config(config)).quantize_model(str(fp32), str(int8), Reader(name, arrays))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--calib", action="append", required=True, help="JPEG folder or Mentra zip (repeatable)")
    # Quark caches every activation of every calibration frame in RAM (~130 MB a frame for the
    # segmenter, more for YOLOX): 120 frames took 15 GB. 16 keeps it near 2-3 GB.
    parser.add_argument("--limit", type=int, default=16, help="calibration frames (default 16)")
    parser.add_argument("--only", choices=("seg", "det"), help="rebuild one model")
    args = parser.parse_args()
    MODELS.mkdir(exist_ok=True)
    os.chdir(MODELS)  # Quark drops quantized_info.csv into the working directory
    images = calibration_images(args.calib, args.limit)
    if len(images) < 8:
        sys.exit(f"only {len(images)} calibration JPEGs; give at least 8")
    print(f"calibrating on {len(images)} frames")

    if args.only != "det":
        seg = MODELS / "seg_fp32.onnx"
        export_seg(seg)
        # Plain XINT8 lost 15-20 points of hand recall on MobileNetV3's depthwise convs; AdaRound
        # (layer-wise rounding fit on the calibration frames) wins it back. ~26 min on this CPU.
        quantize(seg, MODELS / "seg_int8.onnx", [seg_input(i)[0] for i in images], "XINT8_ADAROUND")
    if args.only != "seg":
        release, det = MODELS / "yolox_s.onnx", MODELS / "det_fp32.onnx"
        if not release.is_file():
            urllib.request.urlretrieve(YOLOX_URL, release)
        model = onnx.load(release)
        if model.opset_import[0].version < 13:  # Quark's QDQ path wants opset >= 13
            onnx.save(onnx.version_converter.convert_version(model, 13), release)
        # Tensor names of the 0.1.1rc0 export: Focus output "503", per-level head concats.
        onnx.utils.extract_model(str(release), str(det), ["503"], ["798", "824", "850"])
        quantize(det, MODELS / "det_int8.onnx", [det_input(i)[0] for i in images])
    print("wrote", *sorted(p.name for p in MODELS.glob("*.onnx")))


if __name__ == "__main__":
    main()
