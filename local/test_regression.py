"""Self-check for local/regression/gate.py on synthetic reconstruction.json pairs (no server, no GPU):
python -I local/test_regression.py"""
import json
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "regression"))
import gate  # noqa: E402

PROTOCOL = {"eval_max_side": 960, "eval_target": "frame as captured", "align_protocol": "a", "eval_pose_steps": 100,
            "ssim_window": "11x11 box"}
LEVEL = [random.Random(1).gauss(21, 3.7) for _ in range(12)]  # per-view PSNR spread like the corridor's


def recon(job, shift=0.0, noise=0.3, ssim_shift=0.0, pose="sfm", fallback=None, frames="A", **protocol):
    held = [4 + 8 * i for i in range(12)]
    rows = [{"view": v, "holdout": True, "psnr": LEVEL[i] + shift + noise * (-1) ** i, "ssim": 0.7 + ssim_shift,
             "psnr_aligned": LEVEL[i] + 2 + shift, "psnr_masked": None} for i, v in enumerate(held)]
    rows.append({"view": 0, "holdout": False, "psnr": 30.0, "ssim": 0.9})  # training view: never scored
    psnr = sum(r["psnr"] for r in rows[:-1]) / 12
    return {"job_id": job, "pose_source": pose, "sfm": {"fallback": fallback} if fallback else {},
            "capture": {"frames": [{"file": f"{frames}{n}.jpg", "frame_id": n} for n in range(100)]},
            "evaluation": {"holdout_views": held, "per_view": rows, "holdout_psnr": psnr, "holdout_ssim": 0.7 + ssim_shift,
                           "holdout_psnr_aligned": psnr + 2, **PROTOCOL, **protocol}}


def snap(job, wall=1000, state="complete", **kw):
    return gate.snapshot(recon(job, **kw), {"state": state, "message": "boom" if state == "error" else None}, wall)


def main():
    assert abs(gate.t95(2) - 4.303) < 1e-3 and abs(gate.t95(11) - 2.201) < 1e-3 and abs(gate.t95(60) - 2.000) < 0.01
    base = snap("base")
    assert len(base["per_view"]) == 12 and base["holdout_frames"][0] == "A4.jpg/4"  # held-out rows only, frame identity kept

    same = gate.compare(base, snap("same", noise=0.35))  # same level, different per-view noise
    assert same["verdict"] == "pass", same
    assert same["paired"]["psnr"]["verdict"] == "no measurable difference" and same["paired"]["psnr"]["views"] == 12, same

    better = gate.compare(base, snap("better", shift=1.0))
    assert better["verdict"] == "pass" and better["paired"]["psnr"]["verdict"] == "better", better

    small = gate.compare(base, snap("small", shift=-0.2, noise=0.31))  # measurable but tiny: CI rule fails it
    assert small["verdict"] == "fail" and any("measurable" in f for f in small["failures"]), small

    tiny = snap("tiny", shift=-0.03, noise=0.305)  # measurable but under the 0.1 dB floor (like 6ddc5d4d vs f67481df)
    assert gate.compare(base, tiny)["verdict"] == "pass" and "under the 0.1 dB floor" in " ".join(gate.compare(base, tiny)["notes"])
    assert gate.compare(base, tiny, {"measurable_drop_min_db": 0})["verdict"] == "fail"  # literal CI rule

    drop = gate.compare(base, snap("drop", shift=-0.5, noise=2.0))  # noisy: no measurable CI, but point drop > 0.3
    assert drop["verdict"] == "fail" and any("fell -0.5" in f for f in drop["failures"]), drop

    ssim = gate.compare(base, snap("ssim", ssim_shift=-0.02))
    assert ssim["verdict"] == "fail" and any("SSIM" in f for f in ssim["failures"]), ssim

    slow = gate.compare(base, snap("slow", wall=1300))
    assert slow["verdict"] == "fail" and any("wall time" in f for f in slow["failures"]), slow
    assert gate.compare(base, snap("ok", wall=1240))["verdict"] == "pass"
    unknown = gate.compare(base, snap("nowall", wall=None))
    assert unknown["verdict"] == "pass" and any("wall time not checked" in n for n in unknown["notes"]), unknown

    fb = gate.compare(base, snap("fb", pose="da3", fallback="DA3 cameras used: RuntimeError"))
    assert fb["verdict"] == "fail" and any("fell back to DA3" in f for f in fb["failures"]), fb
    assert gate.compare(snap("b", pose="da3"), snap("c", pose="da3"))["verdict"] == "pass"  # both DA3: not a regression

    err = gate.compare(base, gate.snapshot({}, {"state": "error", "message": "CUDA out of memory"}))
    assert err["verdict"] == "fail" and "CUDA out of memory" in err["failures"][0], err

    proto = gate.compare(base, snap("proto", shift=-3.0, eval_max_side=1280))
    assert proto["verdict"] == "refused" and "eval_max_side" in proto["refused"] and not proto["failures"], proto
    old = gate.compare(base, snap("old", eval_target=None))
    assert old["verdict"] == "refused" and "missing on one side" in old["refused"], old
    other = gate.compare(base, snap("other", frames="B"))  # same view numbers, another capture's photos
    assert other["verdict"] == "refused" and "different source frames" in other["refused"], other
    fewer = gate.snapshot({**recon("fewer"), "evaluation": {**recon("fewer")["evaluation"], "holdout_views": [4, 12]}}, {"state": "complete"})
    assert gate.compare(base, fewer)["verdict"] == "refused"
    caps = gate.compare({**base, "capture_id": "a" * 32}, {**snap("x"), "capture_id": "b" * 32})
    assert caps["verdict"] == "refused" and "different captures" in caps["refused"], caps

    assert gate.overall([same, drop, proto]) == "fail" and gate.overall([same, proto]) == "refused" and gate.overall([same]) == "pass"
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        folder = gate.write_report("test", "t", [{"case": "c", **same}, {"case": "d", **proto}], temp / "rep")
        text = (folder / "report.md").read_text(encoding="utf-8")
        assert "Overall: **refused**" in text and "REFUSED: eval_max_side" in text, text
        assert json.loads((folder / "report.json").read_text())["overall"] == "refused"

        job = temp / ("c" * 32)  # offline fetch from a job folder
        job.mkdir()
        (job / "reconstruction.json").write_text(json.dumps(recon("c" * 32, shift=-1.0)))
        (job / "status.json").write_text(json.dumps({"state": "complete"}))
        (job / "job.json").write_text(json.dumps({"capture_id": "d" * 32}))
        got = gate.fetch(str(job))
        assert got["capture_id"] == "d" * 32 and gate.compare(base, got)["verdict"] == "fail", got

        suite_path = temp / "suite.json"
        suite = {"cases": {"c": {"capture": "d" * 32, "baseline": None}}}
        gate.accept(suite, "c", got, suite_path)
        assert json.loads(suite_path.read_text())["cases"]["c"]["baseline"]["job_id"] == "c" * 32
        for bad in (gate.snapshot({}, {"state": "error"}), {**got, "capture_id": "e" * 32}):
            try:
                gate.accept(suite, "c", bad, suite_path)
                raise AssertionError("accepted a bad baseline")
            except SystemExit:
                pass
    print("regression gate ok")


if __name__ == "__main__":
    main()
