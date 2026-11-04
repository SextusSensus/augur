"""CPU-only self-check: the capture make_synthetic_capture.py writes agrees with its own ground
truth and has the real iOS run's structure. No server, no GPU; about a minute of one core.

    /mnt/models/venv/bin/python local/e2e/test_make_synthetic_capture.py   (inside the augur container)
"""
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_synthetic_capture as m  # noqa: E402

# Structure of the real run b55e9c11a3d5420fae0d29720fb5176c (DFD18BF8-...), read from its files:
# every file kind (SEG = <runid lowercase>-NNNNNN, N = 8-digit camera frame id) ...
REAL_FILES = {
    "run.json", "sealed.json", "cover.jpg", "audio/capture_bundle/audio.wav", "imu/capture_bundle/imu.jsonl",
    "mesh/capture_bundle/mesh/mesh.ply", "mesh/capture_bundle/mesh/mesh.obj", "mesh/capture_bundle/mesh/mesh.mtl",
    "depth/capture_bundle/depth/frame_N.png", "depth/capture_bundle/confidence/frame_N.png",
    "video/capture_bundle/SEG.mov", "metadata/capture_bundle/video/SEG_frames.ndjson",
    "metadata/capture_bundle/video/hevc_diagnostics.json", "metadata/capture_bundle/pose.jsonl",
    "metadata/capture_bundle/tracking_interruptions.json", "metadata/capture_bundle/imu_sync_diagnostics.json",
    "metadata/capture_bundle/metadata/depth_metadata_stream.ndjson", "metadata/capture_bundle/audio/timing.json",
    "metadata/capture_bundle/mesh/mesh_compatibility_report.json",
    "metadata/capture_bundle/mesh/reconstruction_metadata.json",
}
# ... and the dotted key paths of the first record of each JSON file (its frame 0 is limited/initializing).
REAL_KEYS = {
    "imu/capture_bundle/imu.jsonl": "accelerometer accelerometer.x accelerometer.y accelerometer.z alignmentErrorMilliseconds attitudeEuler attitudeEuler.pitch attitudeEuler.roll attitudeEuler.yaw attitudeQuaternion attitudeQuaternion.w attitudeQuaternion.x attitudeQuaternion.y attitudeQuaternion.z captureTimestamp driftMilliseconds gravity gravity.x gravity.y gravity.z gyroscope gyroscope.x gyroscope.y gyroscope.z isInterpolated references rotationRate rotationRate.x rotationRate.y rotationRate.z sampleID samplingFrequency samplingInterval sequenceNumber sessionTimestamp sourceTimestamp synchronizedTimestamp validationWarnings",
    "metadata/capture_bundle/audio/timing.json": "bitDepth channels firstSampleHostTime sampleFrames sampleRate",
    "metadata/capture_bundle/imu_sync_diagnostics.json": "clockVariance driftMilliseconds droppedSampleCount maxOffsetMilliseconds meanOffsetMilliseconds medianOffsetMilliseconds p95OffsetMilliseconds sampleCount",
    "metadata/capture_bundle/mesh/mesh_compatibility_report.json": "blenderCompatible coordinateOrientationValid issues meshLabCompatible normalsPresent objFaceCount objVertexCount plyFaceCount plyVertexCount",
    "metadata/capture_bundle/mesh/reconstruction_metadata.json": "algorithm anchorCount boundingBox boundingBox.maxX boundingBox.maxY boundingBox.maxZ boundingBox.minX boundingBox.minY boundingBox.minZ captureTimestamp coordinateSystem decimationRatio decimationReport decimationReport.facesRemoved decimationReport.inputFaceCount decimationReport.inputVertexCount decimationReport.outputFaceCount decimationReport.outputVertexCount decimationReport.ratio decimationReport.verticesRemoved faceCount integrityReport integrityReport.degenerateTriangleCount integrityReport.disconnectedComponentCount integrityReport.duplicateFaceCount integrityReport.invalidFaceCount integrityReport.invalidVertexCount integrityReport.isExportSafe integrityReport.issues integrityReport.nonManifoldEdgeCount mergeReport mergeReport.duplicateVerticesRemoved mergeReport.inputAnchorCount mergeReport.inputFaceCount mergeReport.inputVertexCount mergeReport.outputFaceCount mergeReport.outputVertexCount mergeReport.strategy mergeReport.weldedVertices mergeStrategy mtlPath objPath pipelineVersion plyPath processingDurationSeconds reconstructionId sessionId sessionTimestamp vertexCount",
    "metadata/capture_bundle/metadata/depth_metadata_stream.ndjson": "compressedSize confidenceFilePath confidenceStatistics confidenceStatistics.confidenceAvailable confidenceStatistics.highCount confidenceStatistics.lowCount confidenceStatistics.mediumCount depthFilePath depthStatistics depthStatistics.depthRangeMax depthStatistics.depthRangeMin depthStatistics.invalidPixelCount depthStatistics.repairedPixelCount depthStatistics.validPixelCount exportDurationMilliseconds frameID height metadataFilePath mode mode.both pixelFormat synchronization synchronization.alignmentErrorMilliseconds synchronization.depthTimestamp synchronization.driftMilliseconds synchronization.frameID synchronization.sessionTimestamp synchronization.synchronizedTimestamp synchronization.videoFrameReference width",
    "metadata/capture_bundle/pose.jsonl": "alignmentErrorMilliseconds captureTimestamp driftMilliseconds exposure exposure.exposureDurationSeconds exposure.exposureOffset exposure.whiteBalanceTemperature frameID intrinsics intrinsics.cx intrinsics.cy intrinsics.fx intrinsics.fy intrinsics.matrix optics optics.fieldOfViewDegreesHorizontal optics.fieldOfViewDegreesVertical optics.focalLengthX optics.focalLengthY references references.depthFrameID references.rgbFrameID relocalizationState rgbFrameTimestamp sessionTimestamp synchronizedTimestamp trackingConfidence trackingReason trackingState transform transform.m00 transform.m01 transform.m02 transform.m03 transform.m10 transform.m11 transform.m12 transform.m13 transform.m20 transform.m21 transform.m22 transform.m23 transform.m30 transform.m31 transform.m32 transform.m33 transform.rotationQuaternionW transform.rotationQuaternionX transform.rotationQuaternionY transform.rotationQuaternionZ transform.translationX transform.translationY transform.translationZ validationWarnings worldMappingStatus",
    "metadata/capture_bundle/tracking_interruptions.json": "durationSeconds endedAt reason startedAt type",
    "metadata/capture_bundle/video/SEG_frames.ndjson": "dropped encodeEndedAtMonotonic encodeStartedAtMonotonic frameID segmentID sessionTimestampMonotonic sourceTimestampSeconds writeCompletedAtMonotonic",
    "metadata/capture_bundle/video/hevc_diagnostics.json": "activeSegmentID averageDiskThroughputBytesPerSecond averageEncoderLatencyMs frameJitterMs p95EncoderLatencyMs peakDiskThroughputBytesPerSecond peakEncoderLatencyMs totalFramesDropped totalFramesEncoded totalFramesReceived",
    "run.json": "endedAt id startedAt",
    "sealed.json": "bundleId sealedAt uploadSeconds",
}
# ... and its HEVC track (ffprobe), the iPhone held upright.
REAL_STREAM = {"codec_name": "hevc", "codec_tag_string": "hvc1", "profile": "Main", "pix_fmt": "yuvj420p",
               "color_range": "pc", "color_space": "smpte170m", "color_transfer": "bt709", "color_primaries": "bt709",
               "time_base": "1/600", "r_frame_rate": "30/1", "has_b_frames": 0}
TOLERANCE = 12  # median |colour error| (0-255) of a correct projection: HEVC at CRF 16 plus 4:2:0 chroma


def keys(value, prefix=""):
    out = set()
    if isinstance(value, dict):
        for k, v in value.items():
            out |= {prefix + k} | keys(v, prefix + k + ".")
    return out


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def png_info(path: Path) -> tuple:
    data = path.read_bytes()
    width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
    return width, height, depth, colour, b"eXIf" in data[:200]


def probe(movie: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_entries",
                          "packet=pts", "-of", "json", str(movie)], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def decode(movie: Path, index: int, upright: bool, size: tuple[int, int]) -> np.ndarray:
    """Decoded frame `index` of a movie as H x W x 3, sensor layout or with the display rotation applied."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", *([] if upright else ["-noautorotate"]), "-i", str(movie),
                          "-vf", f"select=eq(n\\,{index})", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    width, height = size
    return np.frombuffer(raw, np.uint8).reshape(height, width, 3)


def colour_error(image: np.ndarray, K, c2w, points: np.ndarray) -> float:
    """Median over points of the mean |RGB difference| between the image at each point's projection
    and the point's true albedo; inf when no point lands in the image."""
    u, v, z = m.project(points[:, :3], c2w, K)
    seen = m.sample(image, np.where(z > 0, u, -1), v)
    error = np.abs(seen - points[:, 3:6]).mean(axis=1)
    error = error[np.isfinite(error)]
    return float(np.median(error)) if len(error) > len(points) // 2 else math.inf


def pose_of(record: dict) -> tuple[np.ndarray, np.ndarray]:
    """(ARKit c2w, K) as written in a pose.jsonl record."""
    t = record["transform"]
    return (np.array([[t[f"m{r}{c}"] for c in range(4)] for r in range(4)], dtype=np.float64),
            np.array(record["intrinsics"]["matrix"], dtype=np.float64).reshape(3, 3))


def main() -> None:
    temp = Path(tempfile.mkdtemp(prefix="augur-e2e-test-"))
    try:
        check_turn()
        check_capture(temp / "a")
        check_jump(temp / "b")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    print("synthetic capture self-check passed")


def check_turn() -> None:
    """turn() describes exactly the image np.rot90(sensor, -turns), i.e. ffmpeg's autorotate."""
    pose, _ = m.trajectory(m.knobs_for("upright_small"))
    c2w, size = pose(1.0), (48, 27)
    K = np.array([[40.0, 0, 24.3], [0, 40.0, 13.6], [0, 0, 1]])
    sensor = m.render(c2w, K, size)[0]
    for turns in range(4):
        K2, c2w2, size2 = m.turn(K, c2w, size, turns)
        same = (m.render(c2w2, K2, size2)[0] == np.rot90(sensor, -turns)).all(axis=2).mean()
        assert same > 0.99, f"turn({turns}) disagrees with np.rot90 on {1 - same:.1%} of pixels"
    print("turn(): the upright camera matches the rotated image for 0/90/180/270")


def check_capture(out: Path) -> None:
    # Portrait like the real run, three segments, writer drops, a shake, two limited spans.
    made = m.make_capture("upright_small", out, rotation=90, size=(320, 180), duration=3.0, segment=1.2, dropped=3,
                          blur=1, limited=((0.0, 0.3, "initializing"), (1.6, 0.3, "excessiveMotion")))
    gt = json.loads(made["ground_truth"].read_text())
    width, height = gt["size"]
    with zipfile.ZipFile(made["zip"]) as archive:
        names = archive.namelist()
        assert {name.split("/")[0] for name in names} == {gt["run_id"]}, "zip must hold one top folder, the run id"
        archive.extractall(out / "unzipped")
    run = out / "unzipped" / gt["run_id"]
    seg = gt["run_id"].lower()

    # Structure: the real run's file kinds, names and JSON fields.
    kinds = {re.sub(r"frame_\d{8}\.png$", "frame_N.png", re.sub(seg + r"-\d{6}", "SEG", n.split("/", 1)[1])) for n in names}
    assert kinds == REAL_FILES, f"file kinds differ from the real run: extra {kinds - REAL_FILES}, missing {REAL_FILES - kinds}"
    for rel, expected in REAL_KEYS.items():
        path = next(run.glob(rel.replace("SEG", "*")))
        first = lines(path)[0] if path.suffix != ".json" else json.loads(path.read_text())
        first = first[0] if isinstance(first, list) else first
        assert keys(first) == set(expected.split()), f"{rel}: fields differ from the real run: {keys(first) ^ set(expected.split())}"
    depth_size = tuple(gt["depth_size"])
    assert depth_size == (256, 144), depth_size  # 16:9 video -> 256x144 sceneDepth, as in the real run
    for png in sorted(run.glob("depth/capture_bundle/depth/frame_*.png"))[:5]:
        assert png_info(png) == (*depth_size, 16, 0, True), f"{png.name}: want 16-bit grey 256x144 with eXIf"
        assert png_info(png.parent.parent / "confidence" / png.name) == (*depth_size, 8, 0, True)
        assert set(np.unique(np.asarray(Image.open(png.parent.parent / "confidence" / png.name)))) <= {0, 1, 2}

    # Bookkeeping: ids per stream, as the ground truth says.
    frames = {f["frame_id"]: f for f in gt["frames"]}
    poses = {p["frameID"]: p for p in lines(run / "metadata/capture_bundle/pose.jsonl")}
    stamps = {}
    for path in sorted(run.glob("metadata/capture_bundle/video/*_frames.ndjson")):
        for record in lines(path):
            stamps[record["frameID"]] = record
            assert record["segmentID"] == path.name[:-len("_frames.ndjson")]
            assert record["dropped"] == frames[record["frameID"]]["dropped"]
            assert ("dropReason" in record) == record["dropped"], record
            # Every stream stamps one ARFrame time; the importer matches poses to frames by it (5 ms).
            assert record["sourceTimestampSeconds"] == poses[record["frameID"]]["rgbFrameTimestamp"]
    assert sorted(poses) == list(range(gt["poses"])), "a pose for every camera frame"
    assert sorted(stamps) == [f["frame_id"] for f in gt["frames"] if f["segment"] is not None]
    assert not any(frames[i]["skipped"] for i in stamps) and 0 not in stamps, "skipped ids never reach a movie"
    assert sum(f["dropped"] for f in gt["frames"]) == 3 and sum(f["skipped"] for f in gt["frames"]) == 2
    for depth in lines(run / "metadata/capture_bundle/metadata/depth_metadata_stream.ndjson"):
        assert depth["frameID"] % 2 == 0 and depth["synchronization"]["depthTimestamp"] == poses[depth["frameID"]]["rgbFrameTimestamp"]
    for i, record in poses.items():
        truth = frames[i]
        assert record["trackingState"] == truth["tracking"] and record.get("trackingReason") == truth["reason"]
        c2w, K = pose_of(record)
        assert np.allclose(K, truth["K"], atol=2e-3), (i, K, truth["K"])
        if truth["pose_error_m"] == 0 and truth["pose_error_deg"] == 0:
            assert np.allclose(c2w, truth["c2w"], atol=2e-5), f"frame {i}: written pose != true pose"
        assert abs(2 * math.degrees(math.atan(width / (2 * K[0, 0]))) - record["optics"]["fieldOfViewDegreesHorizontal"]) < 1e-3

    # Movies: the iPhone's track, one decoded frame per non-dropped timestamp line, PTS = frame time.
    movies = sorted(run.glob("video/capture_bundle/*.mov"))
    assert len(movies) == gt["segments"] == 3
    for movie in movies:
        info = probe(movie)
        stream = info["streams"][0]
        assert {k: stream.get(k) for k in REAL_STREAM} == REAL_STREAM, {k: stream.get(k) for k in REAL_STREAM}
        assert stream["tags"].get("rotate") == "90" and (stream["width"], stream["height"]) == (width, height)
        ids = sorted(i for i, r in stamps.items() if r["segmentID"] == movie.stem and not r["dropped"])
        assert int(stream["nb_frames"]) == len(ids), (movie.name, stream["nb_frames"], len(ids))
        pts = [p["pts"] for p in info["packets"]]
        assert pts == [20 * (i - ids[0]) for i in ids], f"{movie.name}: PTS must keep the gaps of dropped frames"

    # Geometry: every ground-truth point lies on the scene, and depth PNGs unproject onto it.
    points = np.array(gt["points"], dtype=np.float64)
    assert m.surface_distance(points[:, :3]).max() < 1e-4, "ground-truth points must lie on the scene"
    worst = 0.0
    for depth in sorted(run.glob("depth/capture_bundle/depth/frame_*.png"))[::4]:
        i = int(depth.stem[6:])
        c2w, K = pose_of(poses[i])
        if frames[i]["pose_error_m"] or frames[i]["pose_error_deg"]:
            continue
        K_depth = m.scale_k(K, depth_size[0] / width, depth_size[1] / height)
        mm = np.asarray(Image.open(depth)).astype(np.float64)
        rays = m.pixel_rays(K_depth, depth_size).reshape(-1, 3).astype(np.float64)
        valid = mm.reshape(-1) > 0
        world = c2w[:3, 3] + (mm.reshape(-1, 1)[valid] / 1000) * (rays[valid] @ c2w[:3, :3].T)
        worst = max(worst, float(m.surface_distance(world).max()))
        cast = m.cast(c2w, K_depth, depth_size)[0]
        assert np.abs(cast.reshape(-1)[valid] - mm.reshape(-1)[valid] / 1000).max() < 6e-4, f"{depth.name} != ray cast"
        assert (cast.reshape(-1)[~valid] > m.MAX_DEPTH).all(), f"{depth.name}: zero depth where the scene is in range"
    assert worst < 2e-3, f"depth unprojects {worst * 1000:.1f} mm off the scene"
    print(f"depth: PNG millimetres match the ray cast; unprojected with the written poses, worst {worst * 1000:.2f} mm off the scene")

    # Pixels: ground-truth points projected with the written pose and K land on their own colour,
    # in the coded (sensor) frame and, through turn(), in the upright frame ffmpeg shows.
    turns = gt["rotation"] // 90
    usable = [f for f in gt["frames"] if f["index"] is not None and not f["blurred"] and f["tracking"] == "normal"]
    after_drop = [f for f in usable if frames.get(f["frame_id"] - 1, {}).get("dropped")]
    chosen = {f["frame_id"]: f for f in (*usable[::max(1, len(usable) // 4)], *after_drop)}
    report = []
    for i, truth in sorted(chosen.items()):
        movie = run / "video/capture_bundle" / f"{seg}-{truth['segment'] + 1:06d}.mov"
        mine = points[points[:, 6] == i]
        c2w, K = pose_of(poses[i])
        sensor = decode(movie, truth["index"], False, (width, height))
        upright = decode(movie, truth["index"], True, (height, width) if turns % 2 else (width, height))
        K_up, c2w_up, _ = m.turn(K, c2w, (width, height), turns)
        K_bad, c2w_bad, _ = m.turn(K, c2w, (width, height), turns + 2)  # turned the wrong way round
        errors = (colour_error(sensor, K, c2w, mine), colour_error(upright, K_up, c2w_up, mine),
                  colour_error(upright, K_bad, c2w_bad, mine))
        report.append(errors)
        assert errors[0] <= TOLERANCE and errors[1] <= TOLERANCE, f"frame {i}: colour error {errors[:2]} > {TOLERANCE}"
        assert errors[2] > 3 * max(errors[1], 4), f"frame {i}: a wrongly turned camera should not fit ({errors})"
        nxt = frames.get(i + 1)
        if nxt and nxt["index"] is not None and not nxt["blurred"] and nxt["segment"] == truth["segment"]:
            c2w_next, K_next = pose_of(poses[i + 1])
            cross = colour_error(decode(movie, nxt["index"], False, (width, height)), K_next, c2w_next, mine)
            assert cross <= TOLERANCE + 3, f"frame {i} points seen from frame {i + 1}: colour error {cross}"
    sensor_err, upright_err, wrong = np.array(report).T
    print(f"pixels: {len(report)} frames (incl. {len(after_drop)} right after a dropped frame); median colour error "
          f"sensor {np.median(sensor_err):.1f}, upright {np.median(upright_err):.1f}, wrongly turned {np.median(wrong):.1f}")

    # The importer (local/capture_import.py) reads it without complaint and counts what the truth says.
    sys.path.insert(0, str(HERE.parent))
    try:
        import capture_import
    except ImportError as error:
        print(f"SKIP: capture_import not importable here ({error})")
        return
    summary = capture_import.summarize(run)
    assert summary["problems"] == [], summary["problems"]
    assert summary["video"] == {"segments": 3, "frames": gt["video_frames"], "width": width, "height": height,
                                "rotation": 90}, summary["video"]
    assert (summary["poses"], summary["posed_frames"], summary["depth_frames"], summary["imu_samples"]) == \
        (gt["poses"], gt["video_frames"], gt["depth_frames"], gt["imu_samples"]), summary
    assert summary["run_id"] == gt["run_id"] and summary["duration_s"] == round(gt["run"]["endedAt"] - gt["run"]["startedAt"], 3)
    print(f"importer: summary matches the ground truth ({gt['video_frames']} frames, {gt['poses']} poses, {gt['depth_frames']} depth)")


def check_jump(out: Path) -> None:
    """A relocalization: drift while tracking says normal, limited/relocalizing, then the snap back."""
    jump = dict(segment=1, ramp=1.5, move=(0.45, 0.0, -0.40), yaw=6.0, relocalizing=0.4)
    made = m.make_capture("upright_small", out, rotation=90, size=(96, 54), duration=4.0, segment=2.0, jump=jump)
    gt = json.loads(made["ground_truth"].read_text())
    with zipfile.ZipFile(made["zip"]) as archive:
        poses = [json.loads(line) for line in archive.read(f"{gt['run_id']}/metadata/capture_bundle/pose.jsonl").splitlines()]
        spans = json.loads(archive.read(f"{gt['run_id']}/metadata/capture_bundle/tracking_interruptions.json"))
    at = gt["jump_frame_id"]
    errors = [f["pose_error_m"] for f in gt["frames"]]
    assert at is not None and gt["frames"][at]["skipped"], "the jump lands on the segment boundary"
    assert max(errors[:at]) > 0.55 and errors[at - 1] > 0.55 and max(errors[at:]) == 0, "drift ramps, then snaps back"
    assert any(w.startswith("Translation jump") for w in poses[at]["validationWarnings"]), poses[at]["validationWarnings"]
    before = poses[at - 1]
    assert (before["trackingState"], before["trackingReason"], before["relocalizationState"], before["trackingConfidence"]) == \
        ("limited", "relocalizing", "relocalizing", "low"), before
    assert [s["reason"] for s in spans] == ["relocalizing"], spans
    drifting = [f for f in gt["frames"][:at] if f["pose_error_m"] > 0.05 and f["tracking"] == "normal"]
    assert drifting, "some drifted frames still claim normal tracking, as VIO does"
    print(f"pose jump: {len(drifting)} drifted frames report normal tracking, then a "
          f"{np.linalg.norm(np.subtract(pose_of(poses[at])[0][:3, 3], pose_of(before)[0][:3, 3])):.2f} m snap at frame {at}")


if __name__ == "__main__":
    main()
