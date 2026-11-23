"""Self-check for twin_improve.py against a stub trainer (AUGUR_TWIN_TRAINER; no MuJoCo, no numpy): promotion,
rejection, inconclusive on few instances, the jitter ceiling (champion and baseline), a sim backend mismatch,
convergence (also across calls, skipping failed rounds), budget, resume vs fresh (and a refused resume), the
--synth-focus file, a new twin set's baseline reset, failed rounds (trainer error, time-starved, device, timeout, SIGTERM
on POSIX), the ledger's portability (content keys, relative dirs), and the server hook's twin grouping.

    python -I spatial/service/test_twin_improve.py
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twin_improve as ti  # noqa: E402

# The stub: takes the next item of $FAKE_PLAN per call (logging its argv), writes metrics.json as twin_train does.
# An item: p50 (held-out fingertip error, m), instances [[held_out, succeeded], ...], gate (write the gate block),
# split, jerk (held-out jerk p90, default 1), backend, device (default cpu), starve (RL skipped: bc only), refuse (fail a
# --resume as twin_train refuses one), fail (an error message), sleep (seconds, after writing its pid to $FAKE_PID),
# old_trainer (an argparse error on --synth-seed, as a twin_train from before that flag).
# Several twins: per_run p50 = p50 + 0.01 x the twin's index.
STUB = r'''
import json, os, sys, time
from pathlib import Path
argv = sys.argv[1:]
plan = Path(os.environ["FAKE_PLAN"])
calls = plan.with_suffix(".calls")
n = len(calls.read_text().splitlines()) if calls.exists() else 0
with open(calls, "a") as f:
    f.write(json.dumps(argv) + "\n")
item = json.loads(plan.read_text())[n]
flag = next(i for i, a in enumerate(argv) if a.startswith("--"))
twins, out = argv[:flag - 1], Path(argv[flag - 1])
opt = lambda k: argv[argv.index(k) + 1]
if item.get("old_trainer") and "--synth-seed" in argv:
    print("usage: twin_train.py ...", file=sys.stderr)
    print("twin_train.py: error: unrecognized arguments: --synth-seed 0", file=sys.stderr)
    sys.exit(2)
if item.get("sleep"):
    Path(os.environ["FAKE_PID"]).write_text(str(os.getpid()))
    time.sleep(item["sleep"])
if item.get("refuse") and "--resume" in argv:
    print(json.dumps({"ok": False, "error": "ValueError: checkpoint.pt was trained on another split", "error_kind": "resume_refused"}))
    sys.exit(1)
if item.get("fail"):
    print(json.dumps({"ok": False, "error": item["fail"]}))
    sys.exit(1)
if "--synth-focus" in argv:  # twin_train's read_focus: a JSON list (instance ids here)
    focus = json.loads(Path(opt("--synth-focus")).read_text())
    assert isinstance(focus, list) and all(isinstance(x, int) for x in focus), focus
Path(opt("--status")).write_text(json.dumps({"state": "complete", "progress": 100, "message": "done", "stage": "rl"}))
(out / "checkpoint.pt").write_bytes(b"stub")
inst = item.get("instances", [])
jitter = {"jerk_rad_s3_p90": item.get("jerk", 1.0)}
k, n_val = sum(ok for v, ok in inst if v), sum(1 for v, _ in inst if v)
ctrl = "bc" if item.get("starve") else "rl"
metrics = {"schema": "augur.twin-train.v1", "synthetic": {"simulation": True}, "device": item.get("device", "cpu"),
           "device_note": "the GPU queue was busy" if item.get("device") else None,
           "instances": [{"id": i, "name": "cup", "kind": "cup", "side": 1, "run": 0, "a": 10 * i, "b": 10 * i + 8, "val": v}
                         for i, (v, _) in enumerate(inst)],
           "metrics": {ctrl: {"val": {"fingertip_error_m": {"p50": item["p50"], "p90": 2 * item["p50"]}, "jitter": jitter},
                              "task": {"val": {"success": {"count": k, "of": n_val}} if n_val else {"instances": 0},
                                       "per_instance": [{"name": "cup", "val": v, "grasped": ok, "placed": ok, "upright": True,
                                                         "dropped": False, "sim_unstable": False} for v, ok in inst]}}},
           "provenance": {"split_key": {"val_steps_sha": item.get("split", "s1"), "twin": twins}, "twin": twins[0] if len(twins) == 1 else twins,
                          **({"rl_note": "skipped: 12 s left in --minutes 5"} if item.get("starve") else {})}}
if len(twins) > 1:
    metrics["metrics"][ctrl]["per_run"] = [{"twin": t, "val": {"fingertip_error_m": {"p50": item["p50"] + 0.01 * i}}} for i, t in enumerate(twins)]
if item.get("gate", True):
    metrics["gate"] = {"schema": "augur.twin-train.gate.v1", "split_key_sha": item.get("split", "s1"), "policy": ctrl, "replay": None,
                       ctrl: {"fingertip_error_m": {"p50": item["p50"], "p90": 2 * item["p50"]},
                              "task_success": {"k": k, "n": n_val}, "jitter": jitter},
                       **({"backend": item["backend"]} if item.get("backend") else {})}
(out / "metrics.json").write_text(json.dumps(metrics))
print(json.dumps({"ok": True, "out": str(out)}))
'''


def run(tmp: Path, name: str, plan: list, ledger: Path, twins: list, *flags) -> tuple[int, dict, list]:
    path = tmp / f"{name}.json"
    path.write_text(json.dumps(plan))
    os.environ["FAKE_PLAN"] = str(path)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = ti.main([str(ledger), *map(str, twins), "--status", str(tmp / f"{name}_status.json"), *flags])
    calls = path.with_suffix(".calls")
    return rc, json.loads(buf.getvalue().strip().splitlines()[-1]), [json.loads(x) for x in calls.read_text().splitlines()] if calls.exists() else []


def book(ledger: Path) -> dict:
    return json.loads((ledger / "ledger.json").read_text())


def gate_checks() -> None:
    assert ti.wilson(10, 10) == [0.722, 1.0] and ti.wilson(0, 0) is None
    one = lambda p50, k, n: {"kp_p50": p50, "k": k, "n": n}  # noqa: E731
    assert ti.judge(one(0.08, 1, 2), one(0.10, 1, 2))[0] == "promoted"
    assert ti.judge(one(0.099, 2, 2), one(0.10, 1, 2))[0] == "rejected"  # 2/2 vs 1/2 overlaps: not "better"
    assert ti.judge(one(0.10, 40, 40), one(0.10, 10, 40))[0] == "promoted"  # success clearly up, tracking the same
    assert ti.judge(one(0.20, 40, 40), one(0.10, 10, 40))[0] == "inconclusive"  # success up, tracking worse
    assert ti.judge(one(0.05, 10, 40), one(0.10, 40, 40))[0] == "rejected"  # success clearly down
    assert ti.judge(one(0.05, None, None), one(0.10, 1, 2))[0] == "promoted"  # no held-out instances: tracking only
    champ = {"round": "round_001", "numbers": {"split": "a", "gate": one(0.10, 1, 2)}}
    d = ti.decide({"split": "b", "gate": one(0.30, 0, 2)}, champ, True)
    assert d[0] == "promoted" and "baseline reset" in d[1] and "split changed" in d[1], d
    assert ti.decide({"split": "a", "gate": one(None, 1, 2)}, champ, True)[0] == "rejected"
    # the jitter ceiling: 1.25x the champion's jerk p90, and 1.25x the data set's first baseline's (no compounding)
    jerky = lambda p50, jerk: dict(one(p50, 1, 2), jitter={"jerk_rad_s3_p90": jerk})  # noqa: E731
    d = ti.judge(jerky(0.08, 7.5), jerky(0.10, 5.0))  # better p50, jerk 1.5x: never promoted
    assert d[0] == "rejected" and d[1].startswith("jitter over the ceiling"), d
    d = ti.judge(jerky(0.08, 6.0), jerky(0.10, 5.0))  # jerk 1.2x: the normal rule
    assert d[0] == "promoted" and ", within)" in d[1], d
    assert ti.judge(jerky(0.099, 5.0), jerky(0.10, 5.0))[0] == "rejected"  # within the ceiling, still no gain
    d = ti.judge(jerky(0.08, 1.5), jerky(0.10, 1.25), base_jerk=1.0)  # 1.2x the champion's but 1.5x the baseline's
    assert d[0] == "rejected" and "the baseline's 1" in d[1], d
    # a gate block whose names this reader does not know (no p50 found): the derived numbers decide, and say so
    blind = {"round": "round_001", "numbers": {"split": "a", "gate": one(None, None, None), "derived": one(0.10, 1, 2)}}
    assert ti.decide({"split": "a", "gate": one(None, None, None), "derived": one(0.05, 1, 2)}, blind, True)[0::2] == ("promoted", "derived")
    # the sim backend: a mismatch is not compared; missing on one side (older metrics) compares as before
    warp = {"round": "round_001", "numbers": {"split": "a", "backend": "mujoco_warp", "gate": one(0.10, 1, 2)}}
    d = ti.decide({"split": "a", "backend": "mujoco", "gate": one(0.05, 1, 2)}, warp, True)
    assert d[0] == "inconclusive" and "backend mujoco vs the champion's mujoco_warp" in d[1], d
    assert ti.decide({"split": "a", "gate": one(0.05, 1, 2)}, warp, True)[0] == "promoted"


def loop_checks(tmp: Path) -> None:
    twin_a, twin_b = tmp / "a" / "worker_twin.json", tmp / "b" / "worker_twin.json"
    for t, text in ((twin_a, '{"twin": "a"}'), (twin_b, '{"twin": "b"}')):
        t.parent.mkdir()
        t.write_text(text)
    os.environ["AUGUR_TWIN_TRAINER"] = str(tmp / "stub_trainer.py")
    (tmp / "stub_trainer.py").write_text(STUB)

    # promoted, promoted (resumed, jerk within), rejected (better p50, jerk 1.5x), inconclusive (success lower on 2), converged
    led = tmp / "ledger1"
    plan = [{"p50": 0.10, "instances": [[True, True], [True, False]]}, {"p50": 0.08, "jerk": 1.2, "instances": [[True, True], [True, False]]},
            {"p50": 0.06, "jerk": 1.8, "instances": [[True, True], [True, False]]}, {"p50": 0.06, "instances": [[True, False], [True, False]]}]
    rc, out, calls = run(tmp, "p1", plan, led, [twin_a], "--rounds", "6", "--minutes-per-round", "1")
    b = book(led)
    assert rc == 0 and [e["decision"] for e in b["rounds"]] == ["promoted", "promoted", "rejected", "inconclusive"], b["rounds"]
    assert b["stops"][-1]["reason"] == "converged" and out["stop"]["reason"] == "converged" and out["champion"] == "round_002"
    assert "--resume" not in calls[0] and calls[1][calls[1].index("--resume") + 1] == str((led / "round_001").resolve())
    assert all(c[c.index("--resume") + 1].endswith("round_002") for c in calls[2:])
    assert b["rounds"][0]["why"] == "first round: baseline" and b["rounds"][1]["compared_on"] == "gate"
    assert b["rounds"][1]["focus"] is None and "--synth-focus" not in calls[1]  # no --synth: no focus
    assert ", within)" in b["rounds"][1]["why"] and b["rounds"][2]["why"].startswith("jitter over the ceiling"), b["rounds"][2]["why"]
    assert "intervals overlap" in b["rounds"][3]["why"]
    assert [e["champion_after"] for e in b["rounds"]] == ["round_001", "round_002", "round_002", "round_002"]
    champ = json.loads((led / "champion.json").read_text())
    assert champ["round"] == "round_002" and champ["dir"] == "round_002" and champ["baseline_jerk"] == 1.0, champ  # relative; baseline's jerk kept
    assert json.loads((led / "round_003" / "decision.json").read_text())["decision"] == "rejected"
    assert (led / "round_003" / "checkpoint.pt").is_file() and (led / "round_003" / "train.log").is_file()  # rejected rounds keep their files
    assert not list(led.glob("round_*/trainer.pid"))  # removed once each trainer is done
    assert "--synth-seed" not in calls[0]  # no --synth: no synth seed
    assert b["rounds"][0]["twins"][0]["sha"] == ti.file_sha(twin_a) and b["rounds"][0]["flags"]["seed"] == 1 and b["rounds"][0]["dir"] == "round_001"
    st = json.loads((tmp / "p1_status.json").read_text())
    assert st["state"] == "complete" and st["progress"] == 100 and "converged" in st["message"], st
    # a later call on the same twins stops at once: still converged, nothing trained
    rc, out, calls = run(tmp, "p1b", [], led, [twin_a], "--rounds", "1")
    assert rc == 0 and out["rounds_run"] == 0 and out["stop"]["reason"] == "converged" and not calls
    assert len(book(led)["rounds"]) == 4 and len(book(led)["stops"]) == 2
    # portability: the same ledger and twin content at other paths (a laptop's ledger on a rental) is the same data set
    moved_led, moved = tmp / "moved" / "ledger1", tmp / "moved" / "elsewhere" / "worker_twin.json"
    moved.parent.mkdir(parents=True)
    moved.write_bytes(twin_a.read_bytes())
    import shutil
    shutil.copytree(led, moved_led)
    rc, out, calls = run(tmp, "p1c", [], moved_led, [moved], "--rounds", "1")
    assert rc == 0 and out["stop"]["reason"] == "converged" and not calls, out

    # derived numbers (no gate block), the focus file, a refused resume (error_kind) retrained fresh, the budget stop
    led = tmp / "ledger2"
    plan = [{"p50": 0.10, "gate": False, "instances": [[False, False], [True, False], [False, True]]},
            {"refuse": True},
            {"p50": 0.05, "gate": False, "instances": [[False, True], [True, True], [False, True]]}]
    rc, out, calls = run(tmp, "p2", plan, led, [twin_a], "--rounds", "5", "--minutes-per-round", "20", "--budget-minutes", "45",
                         "--synth", "4", "--randomize")
    b = book(led)
    assert rc == 0 and [e["decision"] for e in b["rounds"]] == ["promoted", "promoted"], b["rounds"]
    assert b["stops"][-1]["reason"] == "budget" and len(calls) == 3
    assert "--resume" in calls[1] and "--resume" not in calls[2] and b["rounds"][1]["resumed_from"] is None
    assert "refused" in b["rounds"][1]["resume_note"] and b["rounds"][1]["compared_on"] == "derived"
    assert "--randomize" in calls[0] and calls[0][calls[0].index("--synth") + 1] == "4" and "--synth-focus" not in calls[0]
    assert all(c[c.index("--synth-seed") + 1] == "0" for c in calls) and b["rounds"][0]["flags"]["synth_seed"] == 0  # fixed: the cache is reused
    assert calls[0][calls[0].index("--seed") + 1] == "1" and calls[2][calls[2].index("--seed") + 1] == "2"
    focus = json.loads(Path(calls[1][calls[1].index("--synth-focus") + 1]).read_text())
    # only the failed training instance 0: not the failed held-out 1, nor the training cup 2 that shares its name and hand
    assert focus == [0], focus
    detail = b["rounds"][1]["focus"]
    assert [f["id"] for f in detail["train_failed"]] == [0] and "held_out_failed" not in detail, detail
    assert b["rounds"][1]["numbers"]["derived"]["kp"].endswith("fingertip_error_m") and "gate" not in b["rounds"][1]["numbers"]

    # a new twin set: trained fresh, champion as a baseline reset even with worse numbers (not comparable), old champion kept
    rc, out, calls = run(tmp, "p3", [{"p50": 0.20, "instances": [[True, False]]}], led, [twin_b, twin_a], "--rounds", "1")
    b = book(led)
    e = b["rounds"][-1]
    assert rc == 0 and e["round"] == "round_003" and e["decision"] == "promoted" and "new data set" in e["why"] and "baseline reset" in e["why"]
    assert "--resume" not in calls[0] and e["champion_before"] == "round_002" and b["stops"][-1]["reason"] == "rounds"
    order = sorted([str(twin_a.resolve()), str(twin_b.resolve())], key=ti.file_sha)
    assert calls[0][:2] == order  # by content: one twin set, one order on every machine
    after = 0.20 + 0.01 * order.index(str(twin_a.resolve()))  # the stub's per_run p50 of twin a
    assert e["old_twins_check"] == {str(twin_a.resolve()): {"before": 0.05, "after": after}}, e["old_twins_check"]  # b: not in the old set
    assert f"a 5.00 cm -> {after * 100:.2f} cm" in e["why"] and "not gating" in e["why"], e["why"]
    assert (led / "round_002" / "metrics.json").is_file()

    # a failed trainer: recorded, the loop stops, the champion is untouched, the status says error
    led = tmp / "ledger3"
    rc, out, _ = run(tmp, "p4", [{"fail": "RuntimeError: MuJoCo went unstable"}], led, [twin_a], "--rounds", "3")
    b = book(led)
    assert rc == 1 and not out["ok"] and b["rounds"][0]["decision"] == "failed" and "MuJoCo" in b["rounds"][0]["why"]
    assert b["stops"][-1]["reason"] == "trainer_failed" and not (led / "champion.json").exists()
    assert json.loads((tmp / "p4_status.json").read_text())["state"] == "error"

    # --device cuda that ran on the CPU: failed, not compared; --gpu-slot-held passed through
    led = tmp / "ledger4"
    rc, out, calls = run(tmp, "p5", [{"p50": 0.10, "device": "cpu"}], led, [twin_a], "--device", "cuda", "--gpu-slot-held")
    e = book(led)["rounds"][0]
    assert rc == 1 and e["decision"] == "failed" and e["why"].startswith("device:") and "busy" in e["why"], e["why"]
    assert "--gpu-slot-held" in calls[0] and calls[0][calls[0].index("--device") + 1] == "cuda" and not (led / "champion.json").exists()

    # time-starved (RL skipped): failed, its own stop, and skipped by the convergence count
    led = tmp / "ledger5"
    rc, out, _ = run(tmp, "p6", [{"p50": 0.10}, {"p50": 0.099}, {"p50": 0.05, "starve": True}], led, [twin_a], "--rounds", "5")
    b = book(led)
    assert rc == 1 and [e["decision"] for e in b["rounds"]] == ["promoted", "rejected", "failed"] and out["stop"]["reason"] == "time_starved"
    assert b["rounds"][2]["why"].startswith("time-starved") and "skipped: 12 s" in b["rounds"][2]["why"]
    rc, out, calls = run(tmp, "p6b", [{"p50": 0.099}], led, [twin_a], "--rounds", "5")  # rejected, [failed skipped], rejected
    assert rc == 0 and out["rounds_run"] == 1 and out["stop"]["reason"] == "converged", out

    # a round past its wall timeout: the trainer is killed, the round fails
    led = tmp / "ledger6"
    os.environ["FAKE_PID"] = str(tmp / "stub.pid")
    extra, ti.TIMEOUT_EXTRA_S = ti.TIMEOUT_EXTRA_S, 1.0
    try:
        t0 = time.monotonic()
        rc, out, _ = run(tmp, "p7", [{"p50": 0.1, "sleep": 60}], led, [twin_a], "--minutes-per-round", "0.01")
    finally:
        ti.TIMEOUT_EXTRA_S = extra
    e = book(led)["rounds"][0]
    assert rc == 1 and e["decision"] == "failed" and e["why"].startswith("timeout") and time.monotonic() - t0 < 30, (e["why"], time.monotonic() - t0)
    assert not alive(int((tmp / "stub.pid").read_text()))

    # an older twin_train without --synth-seed: the round runs again without it, and the ledger says so
    led = tmp / "ledger8"
    rc, out, calls = run(tmp, "p9", [{"old_trainer": True}, {"p50": 0.1}], led, [twin_a], "--rounds", "1", "--synth", "2")
    e = book(led)["rounds"][0]
    assert rc == 0 and e["decision"] == "promoted" and "--synth-seed" in calls[0] and "--synth-seed" not in calls[1], calls
    assert e["flags"]["synth_seed"] is None and "--synth-seed" not in e["argv"]

    # a trainer a SIGKILLed call left running (its pid in <round>/trainer.pid) is killed before the next call starts
    if os.name == "posix":
        stale_dir = tmp / "ledger9" / "round_001"
        stale_dir.mkdir(parents=True)
        stale = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", str(stale_dir)], start_new_session=True)
        (stale_dir / "trainer.pid").write_text(str(stale.pid))
        rc, out, _ = run(tmp, "p10", [{"p50": 0.1}], tmp / "ledger9", [twin_a], "--rounds", "1")
        assert rc == 0 and stale.wait(timeout=10) == -signal.SIGKILL and not (stale_dir / "trainer.pid").exists()

    # SIGTERM (the server's cancel) takes the trainer down with it (POSIX: its own session, killed as a group)
    if os.name == "posix":
        (tmp / "stub.pid").unlink()
        plan = tmp / "p8.json"
        plan.write_text(json.dumps([{"p50": 0.1, "sleep": 60}]))
        proc = subprocess.Popen([sys.executable, "-I", str(Path(ti.__file__)), str(tmp / "ledger7"), str(twin_a)],
                                env={**os.environ, "FAKE_PLAN": str(plan)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if (tmp / "stub.pid").is_file():
                break
            time.sleep(0.05)
        pid = int((tmp / "stub.pid").read_text())
        assert alive(pid)
        proc.send_signal(signal.SIGTERM)
        assert proc.wait(timeout=30) == 143 and not alive(pid)


def alive(pid: int) -> bool:
    """A running process (a zombie or a reaped one is not); Windows: unchecked (proc.kill there, no process group)."""
    stat = Path(f"/proc/{pid}/stat")
    if os.name != "posix" or not Path("/proc").is_dir():
        return False
    try:
        return stat.read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def focus_checks(tmp: Path) -> None:
    """Held-out outcomes never reach the focus: flipping every held-out result leaves it unchanged."""
    insts = [{"id": i, "name": "cup", "side": 1, "run": 0, "val": v, "a": i, "b": i + 1} for i, v in enumerate([False, True, False, True])]
    for held_out_ok in (True, False):
        oks = [False, held_out_ok, True, held_out_ok]
        champ_dir = tmp / f"champ_{held_out_ok}"
        champ_dir.mkdir()
        (champ_dir / "metrics.json").write_text(json.dumps({"instances": insts, "metrics": {"rl": {"task": {"per_instance": [
            {"name": "cup", "val": i["val"], "grasped": ok, "placed": ok, "upright": True, "dropped": False} for i, ok in zip(insts, oks)]}}}}))
        path, detail = ti.write_focus(champ_dir, {"round": "round_001", "numbers": {"controller": "rl"}}, champ_dir)
        assert json.loads(path.read_text()) == [0] and detail["ids"] == [0] and "held_out_failed" not in detail, detail


def hook_checks(tmp: Path) -> None:
    bucket = tmp / "bucket"
    robot = {"robot": {"model": "T2", "scale": 1.15, "pivot_m": [0.0, 0.72, 0.0]}, "body": {"neck_height_m": 1.3}}
    for twin, capture, task, state, scale in (("t1", "c1", "Load the  Dishwasher", "complete", 1.15), ("t2", "c2", "load the dishwasher", "complete", 1.15),
                                              ("t3", "c3", "laundry", "complete", 1.15), ("t4", "c4", "load the dishwasher", "complete", 1.2),
                                              ("t5", "c1", "Load the  Dishwasher", "running", 1.15)):
        (bucket / "captures" / capture).mkdir(parents=True, exist_ok=True)
        (bucket / "captures" / capture / "capture.json").write_text(json.dumps({"capture_id": capture, "label": {"task": task}}))
        folder = bucket / "worker-twins" / twin
        folder.mkdir(parents=True)
        (folder / "request.json").write_text(json.dumps({"capture_id": capture}))
        (folder / "status.json").write_text(json.dumps({"state": state}))
        (folder / "worker_twin.json").write_text(json.dumps({**robot, "robot": {**robot["robot"], "scale": scale}}))
    task, ledger, twins = ti.same_task_twins(bucket, "t1")
    assert task == "load the dishwasher" and ledger == bucket / "twin-ledgers" / "load-the-dishwasher-t2", (task, ledger)
    assert [t.parent.name for t in twins] == ["t1", "t2"], twins
    os.environ.pop("AUGUR_TWIN_IMPROVE_MINUTES", None)
    assert ti.enqueue_after_twin("t1").startswith("off")


def main() -> int:
    gate_checks()
    with tempfile.TemporaryDirectory() as tmp:
        focus_checks(Path(tmp))
        loop_checks(Path(tmp))
        hook_checks(Path(tmp))
    print("twin_improve self-check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
