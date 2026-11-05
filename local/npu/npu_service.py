"""Person masks and object boxes on the AMD Ryzen AI NPU, for Augur in Docker.

Runs natively on Windows with the ryzen-ai-1.7.1 conda python (Docker's WSL2 VM cannot see the NPU):
  python local/npu/npu_service.py               serve on 127.0.0.1:8790 (start_npu_service.ps1)
  python local/npu/npu_service.py --bench JPEG  NPU vs CPU latency per frame
  python local/npu/npu_service.py --selftest    assert-based check of the post-processing

  GET  /health   providers, NPU device, models, share of ops on the NPU
  POST /segment  JPEG body -> PNG, 0/255, frame size: 255 = person (the wearer's hands and arms too)
  POST /detect   JPEG body -> JSON boxes in frame pixels (x, y = top-left corner), COCO classes

Models (build_models.py): DeepLabV3-MobileNetV3 (torchvision, BSD-3) and YOLOX-S (Megvii,
Apache-2.0); Quark XINT8 on the NPU (VitisAI EP), fp32 on the CPU. Placement per model, by choice:
  AUGUR_NPU_SEG_PROVIDER=npu|cpu (default npu: AdaRound int8 keeps fp32's hand recall)
  AUGUR_NPU_DET_PROVIDER=npu|cpu (default npu: ~3x faster than fp32 on the CPU)
  AUGUR_NPU_FORCE_CPU=1          both on the CPU
A model placed on the NPU that cannot get it runs fp32 on the CPU instead, and says so:
"fallback": true in /health (top level and per model) and X-NPU-Fallback: 1. A model placed on the
CPU by choice is not a fallback.
"""
import io
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_models import DET_SIZE, MODELS, SEG_SIZE, det_input, seg_input  # noqa: E402  (one preprocessing, shared)

# The VitisAI EP writes its partition report (cache/<name>/vitisai_ep_report.json) only when asked.
os.environ.setdefault("XLNX_ONNX_EP_REPORT_FILE", "vitisai_ep_report.json")
HOST, PORT = "127.0.0.1", int(os.environ.get("AUGUR_NPU_PORT", "8790"))
# Measured on two Mentra runs (README): the AdaRound int8 segmenter on the NPU keeps fp32's hand-joint
# recall (0.88/0.88 vs 0.87/0.89; plain XINT8 lost 15-20 points). Detection on the NPU is ~3x faster.
DEFAULT_PLACEMENT = {"seg": "npu", "det": "npu"}
PERSON = 15  # VOC label index in the DeepLabV3 COCO-with-VOC-labels weights
MAX_BODY = 20 << 20
COCO = ("person bicycle car motorcycle airplane bus train truck boat traffic_light fire_hydrant stop_sign "
        "parking_meter bench bird cat dog horse sheep cow elephant bear zebra giraffe backpack umbrella handbag "
        "tie suitcase frisbee skis snowboard sports_ball kite baseball_bat baseball_glove skateboard surfboard "
        "tennis_racket bottle wine_glass cup fork knife spoon bowl banana apple sandwich orange broccoli carrot "
        "hot_dog pizza donut cake chair couch potted_plant bed dining_table toilet tv laptop mouse remote keyboard "
        "cell_phone microwave oven toaster sink refrigerator book clock vase scissors teddy_bear hair_drier "
        "toothbrush").split()
COCO = [name.replace("_", " ") for name in COCO]


def install_path() -> Path:
    return Path(os.environ.get("RYZEN_AI_INSTALLATION_PATH", r"C:\Program Files\RyzenAI\1.7.1"))


def npu_options(name: str) -> dict:
    # Phoenix (PHX/HPT): the X1 CNN target and its 4x4 overlay, as the Ryzen AI quicktest sets them.
    # The EP keeps its compiled model and vitisai_ep_report.json in cache/<name> (it must exist).
    (MODELS / "cache" / name).mkdir(parents=True, exist_ok=True)
    return {"target": "X1", "xlnx_enable_py3_round": 0, "cache_dir": str(MODELS / "cache"), "cache_key": name,
            "xclbin": str(install_path() / "voe-4.0-win_amd64" / "xclbins" / "phoenix" / "4x4.xclbin")}


def ops_share(name: str) -> dict | None:
    """Node counts from the VitisAI EP's partition report (rewritten each time it compiles the model).
    VITIS_EP_CPU (Q/DQ ops the EP keeps on the CPU) counts as CPU."""
    try:
        report = json.loads((MODELS / "cache" / name / "vitisai_ep_report.json").read_text())
    except (OSError, ValueError):
        return None
    counts = {d.get("name"): d.get("nodeNum", 0) for d in report.get("deviceStat", [])}
    total = counts.get("all") or sum(v for k, v in counts.items() if k != "all") or 0
    npu = counts.get("NPU", 0)
    return {"nodes": total, "npu_nodes": npu, "cpu_nodes": counts.get("CPU", 0) + counts.get("VITIS_EP_CPU", 0),
            "npu_share": round(npu / total, 3) if total else 0.0}


def placement(name: str) -> str:
    """"npu" or "cpu" for model `name` ("seg" or "det"), from the environment (module docstring)."""
    if os.environ.get("AUGUR_NPU_FORCE_CPU") == "1":
        return "cpu"
    key = f"AUGUR_NPU_{name.upper()}_PROVIDER"
    value = os.environ.get(key, DEFAULT_PLACEMENT[name]).strip().lower()
    if value not in ("npu", "cpu"):
        raise SystemExit(f"{key} must be npu or cpu, not {value!r}")
    return value


def load(name: str, want: str) -> dict:
    """{"session", "placement", "provider", "fallback", "file", "error"}: int8 on the NPU when `want` is
    "npu", else fp32 on the CPU. fallback = it wanted the NPU and could not get it."""
    error = None
    if want == "npu":
        try:
            options = npu_options(name)
            (MODELS / "cache" / name / "vitisai_ep_report.json").unlink(missing_ok=True)  # no stale op counts
            session = ort.InferenceSession(str(MODELS / f"{name}_int8.onnx"), providers=["VitisAIExecutionProvider"],
                                           provider_options=[options])
            ops = ops_share(name)
            # The EP stays "active" even when its compiler gives up and puts 0 ops on the NPU.
            if session.get_providers()[0] == "VitisAIExecutionProvider" and ops and ops["npu_nodes"]:
                return {"session": session, "placement": want, "provider": "VitisAIExecutionProvider", "fallback": False,
                        "file": f"{name}_int8.onnx", "error": None}
            error = f"no ops on the NPU (providers {session.get_providers()}, partition {ops})"
        except Exception as caught:  # no NPU, no driver, missing model: serve from the CPU instead
            error = f"{type(caught).__name__}: {caught}"[:500]
    session = ort.InferenceSession(str(MODELS / f"{name}_fp32.onnx"), providers=["CPUExecutionProvider"])
    return {"session": session, "placement": want, "provider": "CPUExecutionProvider", "fallback": want == "npu",
            "file": f"{name}_fp32.onnx", "error": error}


def detector_label(model: dict) -> str:
    if model["provider"] == "VitisAIExecutionProvider":
        return "YOLOX-S int8 (Ryzen AI NPU)"
    return "YOLOX-S fp32 (CPU fallback)" if model["fallback"] else "YOLOX-S fp32 (CPU)"


def person_mask(logits: np.ndarray, width: int, height: int, valid: tuple[int, int] = SEG_SIZE) -> np.ndarray:
    """(1, 21, h, w) low-res logits -> (height, width) uint8, 255 where person beats every other class.
    `valid` is the (width, height) of the model input the frame filled (seg_input's letterbox)."""
    logits = logits[0]
    margin = logits[PERSON] - np.delete(logits, PERSON, axis=0).max(axis=0)
    if tuple(valid) != SEG_SIZE:  # letterboxed: back to input pixels, drop the padding
        margin = cv2.resize(margin.astype(np.float32), SEG_SIZE, interpolation=cv2.INTER_LINEAR)[:valid[1], :valid[0]]
    margin = cv2.resize(margin.astype(np.float32), (width, height), interpolation=cv2.INTER_LINEAR)
    return np.where(margin > 0, 255, 0).astype(np.uint8)


def yolox_boxes(raw: np.ndarray, scale: float, width: int, height: int,
                score_min: float = 0.35, iou: float = 0.45) -> list[dict]:
    """Decode YOLOX's raw (1, 8400, 85) head, class-wise NMS, back to frame pixels."""
    grids, strides = [], []
    for stride in (8, 16, 32):
        side = DET_SIZE // stride
        ys, xs = np.mgrid[:side, :side]
        grids.append(np.stack([xs, ys], -1).reshape(-1, 2))
        strides.append(np.full((side * side, 1), stride))
    grid, stride = np.concatenate(grids), np.concatenate(strides)
    raw = raw[0]
    centre = (raw[:, :2] + grid) * stride / scale
    size = np.exp(np.clip(raw[:, 2:4], -10, 10)) * stride / scale
    scores = raw[:, 4:5] * raw[:, 5:]
    classes, best = scores.argmax(1), scores.max(1)
    keep = best >= score_min
    xywh = np.concatenate([centre - size / 2, size], 1)[keep]
    classes, best = classes[keep], best[keep]
    out = []
    for cls in np.unique(classes):
        index = np.flatnonzero(classes == cls)
        for i in np.array(cv2.dnn.NMSBoxes(xywh[index].tolist(), best[index].tolist(), score_min, iou)).reshape(-1):
            x, y, w, h = xywh[index[i]]
            x0, y0 = max(0.0, x), max(0.0, y)
            x1, y1 = min(float(width), x + w), min(float(height), y + h)
            if x1 > x0 and y1 > y0:
                out.append({"className": COCO[cls], "classId": int(cls), "confidence": round(float(best[index[i]]), 4),
                            "x": round(x0, 1), "y": round(y0, 1), "width": round(x1 - x0, 1), "height": round(y1 - y0, 1)})
    return sorted(out, key=lambda d: -d["confidence"])


class Models:
    def __init__(self, seg: str | None = None, det: str | None = None):
        """seg/det: "npu" or "cpu"; None = placement() from the environment."""
        self.seg, self.det = load("seg", seg or placement("seg")), load("det", det or placement("det"))
        self.lock = threading.Lock()  # ponytail: one request at a time; ~50-100 ms each

    def segment(self, image: Image.Image) -> np.ndarray:
        tensor, valid = seg_input(image)
        with self.lock:
            logits = self.seg["session"].run(None, {self.seg["session"].get_inputs()[0].name: tensor})[0]
        return person_mask(logits, image.width, image.height, valid)

    def detect(self, image: Image.Image) -> list[dict]:
        tensor, scale = det_input(image)
        with self.lock:
            maps = self.det["session"].run(None, {self.det["session"].get_inputs()[0].name: tensor})
        # The three per-stride head maps -> YOLOX's (1, 8400, 85), as the cut-off graph tail did.
        raw = np.concatenate([m.reshape(1, 85, -1) for m in maps], 2).transpose(0, 2, 1)
        return yolox_boxes(raw, scale, image.width, image.height)

    def describe(self) -> dict:
        return {key: {k: v for k, v in model.items() if k != "session"}
                | {"ops": ops_share(key) if model["provider"] == "VitisAIExecutionProvider" else None}
                for key, model in (("seg", self.seg), ("det", self.det))}


def npu_device() -> str | None:
    try:
        text = subprocess.run([r"C:\Windows\System32\AMD\xrt-smi.exe", "examine"], capture_output=True,
                              text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    # "|[0066:00:01.1]  |NPU Phoenix  |" in the device table, plus the firmware line above it.
    name = next((cell.strip() for line in text.splitlines() if line.startswith("|[")
                 for cell in line.split("|") if "NPU" in cell), None)
    firmware = next((line.split(":", 1)[1].strip() for line in text.splitlines() if "NPU Firmware" in line), None)
    return name and f"{name} (firmware {firmware})"


def png(mask: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(mask, "L").save(buffer, "PNG", optimize=False)
    return buffer.getvalue()


def make_handler(models: Models, device: str | None):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code: int, body: bytes, kind: str, extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def json(self, code: int, payload: dict):
            self.reply(code, json.dumps(payload).encode(), "application/json")

        def do_GET(self):
            if self.path.split("?")[0] != "/health":
                return self.json(404, {"error": "not found"})
            self.json(200, {"ok": True, "providers": ort.get_available_providers(), "npu_device": device,
                            "fallback": models.seg["fallback"] or models.det["fallback"], "models": models.describe()})

        def do_POST(self):
            route = self.path.split("?")[0]
            if route not in ("/segment", "/detect"):
                return self.json(404, {"error": "not found"})
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BODY:
                return self.json(413 if length else 400, {"error": f"send one JPEG of 1 byte to {MAX_BODY} bytes"})
            try:
                image = Image.open(io.BytesIO(self.rfile.read(length)))
                image.load()
                image = image.convert("RGB")
            except Exception as error:
                return self.json(400, {"error": f"not a decodable image: {error}"})
            start = time.perf_counter()
            model = models.seg if route == "/segment" else models.det
            meta = {"X-NPU-Provider": model["provider"], "X-NPU-Fallback": str(int(model["fallback"]))}
            if route == "/segment":
                mask = models.segment(image)
                meta["X-Mask-Fraction"] = f"{(mask > 0).mean():.4f}"
                meta["X-Inference-Ms"] = f"{(time.perf_counter() - start) * 1000:.1f}"
                return self.reply(200, png(mask), "image/png", meta)
            boxes = models.detect(image)
            self.json(200, {"detections": boxes, "frameWidth": image.width, "frameHeight": image.height,
                            "detector": detector_label(model),
                            "provider": model["provider"], "fallback": model["fallback"],
                            "inferenceMs": round((time.perf_counter() - start) * 1000, 1)})

        def log_message(self, fmt, *args):
            sys.stderr.write("npu %s\n" % (fmt % args))

    return Handler


def bench(paths: list[str], runs: int = 20) -> None:
    """ms per frame: "frame" = preprocess + inference + post-process (JPEG decode and HTTP excluded),
    "model" = session.run alone. NPU int8, the same int8 graph on the CPU, and the fp32 CPU fallback."""
    images = [Image.open(p).convert("RGB") for p in paths]

    def timed(fn) -> str:
        fn(0)  # warm-up (the first NPU call loads the overlay)
        times = []
        for i in range(runs):
            start = time.perf_counter()
            fn(i % len(images))
            times.append((time.perf_counter() - start) * 1000)
        return f"p50 {np.median(times):6.1f} ms  p95 {np.percentile(times, 95):6.1f} ms"

    for label, models in (("NPU int8", Models("npu", "npu")), ("CPU fp32", Models("cpu", "cpu"))):
        for name, task, prep in (("seg", "segment", seg_input), ("det", "detect", det_input)):
            model = getattr(models, name)
            session, tensors = model["session"], [prep(image)[0] for image in images]
            feed = session.get_inputs()[0].name
            print(f"{label} {task:7s} {model['provider']:25s} frame {timed(lambda i: getattr(models, task)(images[i]))}"
                  f" | model {timed(lambda i: session.run(None, {feed: tensors[i]}))}")
    for name, prep in (("seg", seg_input), ("det", det_input)):  # quantisation cost without the NPU
        session = ort.InferenceSession(str(MODELS / f"{name}_int8.onnx"), providers=["CPUExecutionProvider"])
        tensors, feed = [prep(image)[0] for image in images], session.get_inputs()[0].name
        print(f"CPU int8 {name} model {timed(lambda i: session.run(None, {feed: tensors[i]}))}")
    print("ops on the NPU:", {name: ops_share(name) for name in ("seg", "det")})


def selftest() -> None:
    logits = np.zeros((1, 21, 4, 8), np.float32)
    logits[0, PERSON, :, 4:] = 5.0  # person on the right half
    mask = person_mask(logits, 80, 40)
    assert mask.shape == (40, 80) and mask[:, :30].max() == 0 and mask[:, 50:].min() == 255
    assert Image.open(io.BytesIO(png(mask))).size == (80, 40)
    tall = np.zeros((1, 21, 23, 40), np.float32)
    tall[0, PERSON, :, :7] = 5.0  # person in the left 7 of the 13 columns a 202x360 portrait frame fills
    mask = person_mask(tall, 540, 960, (202, 360))
    assert mask.shape == (960, 540) and mask[:, :200].min() == 255 and mask[:, 340:].max() == 0
    _, valid = seg_input(Image.new("RGB", (540, 960)))
    assert valid == (202, 360), valid
    raw = np.full((1, 8400, 85), -20.0, np.float32)
    raw[0, :, 4:] = 0.0
    raw[0, 0, :5] = [0.5, 0.5, np.log(4), np.log(2), 0.9]  # cell (0,0) stride 8: centre (4,4), 32x16 px
    raw[0, 0, 5 + 39] = 1.0  # bottle
    raw[0, 1, :5] = [0.5, 0.5, np.log(4), np.log(2), 0.5]  # neighbour, overlaps -> suppressed by NMS
    raw[0, 1, 5 + 39] = 1.0
    boxes = yolox_boxes(raw, scale=0.5, width=1280, height=720)
    assert len(boxes) == 1 and boxes[0]["className"] == "bottle", boxes
    assert boxes[0]["x"] == 0.0 and boxes[0]["width"] == 40.0 and boxes[0]["height"] == 24.0, boxes  # clipped at x=0, y=0
    assert len(COCO) == 80
    saved = {k: os.environ.pop(k, None) for k in ("AUGUR_NPU_FORCE_CPU", "AUGUR_NPU_SEG_PROVIDER", "AUGUR_NPU_DET_PROVIDER")}
    assert (placement("seg"), placement("det")) == (DEFAULT_PLACEMENT["seg"], DEFAULT_PLACEMENT["det"])
    os.environ["AUGUR_NPU_SEG_PROVIDER"] = " NPU"
    assert placement("seg") == "npu"
    os.environ["AUGUR_NPU_FORCE_CPU"] = "1"
    assert placement("seg") == placement("det") == "cpu"
    for key, value in saved.items():
        os.environ.pop(key, None)
        if value is not None:
            os.environ[key] = value
    assert detector_label({"provider": "CPUExecutionProvider", "fallback": False}) == "YOLOX-S fp32 (CPU)"
    print("npu_service selftest ok")


def main() -> None:
    if "--selftest" in sys.argv:
        return selftest()
    if "--bench" in sys.argv:
        return bench(sys.argv[sys.argv.index("--bench") + 1:])
    # Bind first: a second copy fails here at once instead of after compiling. No SO_REUSEADDR, which
    # on Windows would let two copies share the port and split the requests between them.
    ThreadingHTTPServer.allow_reuse_address = False
    server = ThreadingHTTPServer((HOST, PORT), BaseHTTPRequestHandler)
    models = Models()
    device = npu_device()
    server.RequestHandlerClass = make_handler(models, device)
    print(json.dumps({"listening": f"http://{HOST}:{PORT}", "npu_device": device, "models": models.describe()}), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
