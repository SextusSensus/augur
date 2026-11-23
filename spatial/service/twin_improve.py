"""Rounds of training on the worker twins, each kept only if it beats the champion on held-out data: train
(spatial/service/twin_train.py), gate, promote or reject, repeat. Stdlib only; the trainer runs as a subprocess on this
same Python.

    /mnt/models/venv/bin/python spatial/service/twin_improve.py <ledger dir> <worker_twin.json> [<worker_twin.json> ...]
        [--rounds 3] [--minutes-per-round 20] [--budget-minutes B] [--device cpu|cuda] [--gpu-slot-held]
        [--profile default|rental] [--reference raw|cleaned] [--task T] [--segments S] [--objects O] [--synth N]
        [--synth-weight W] [--randomize] [--status <status.json>]

Round k trains into <ledger>/round_<k> (k numbers on from the ledger's highest round). It continues the champion
(--resume <champion dir>) when the champion was trained on the same twins with the same --reference, --profile,
--segments and --objects (by content: file digests, so a ledger copied between a laptop and a rental keeps its data
sets; the twins go to twin_train in digest order) and has a checkpoint.pt; else it trains fresh. When twin_train
refuses the resume (error_kind "resume_refused", or "start fresh" in its error), the round is trained again fresh and
the ledger says why. --randomize, --gpu-slot-held and --synth N / --synth-weight W are passed through; with --synth
also --synth-seed SYNTH_SEED (fixed, so twin_train's synthetic-variant cache is reused across rounds; dropped when an
older twin_train does not know it; flags.synth_seed says which). With --synth,
it also gets --synth-focus <round>/focus.json (a JSON list of instance ids): the CHAMPION's failed TRAINING-split
instances on the same twins (the policy to beat; after a rejected round that is not the previous round). Held-out
results are never read for it, not even matched by name or hand: the gate's data must not steer what is trained on.
The ledger's "focus" says which failures put which ids in. Every round gets --seed <k>, so a fresh retrain on the same
data is not the same run again.

## What the numbers are
twin_train's held-out (val) numbers: closed-loop MuJoCo rollouts of the T2 against held-out blocks of the REAL worker
demo (the twin's retargeted answers), nominal physics (no --randomize). Synthetic demos (--synth) only ever train; they
are never in the held-out set. The rollouts are simulation, so a promotion says "better at following held-out real demo
stretches in the sim", not "better on the robot". metrics.json "gate" (augur.twin-train.gate.v1) is read as
gate.policy (the controller that would ship), gate.split_key_sha, gate.backend and gate.device (the simulator), and
gate.<policy>.{fingertip_error_m: {p50, p90} (worker metres), task_success: {k, n, wilson95}, jitter}.
Every round is also read the older way (metrics.<ctrl>.val.fingertip_error_m p50/p90,
metrics.<ctrl>.task.val.success count/of, metrics.<ctrl>.val.jitter; the controller rl, else bc), so rounds from
before the gate block still compare: two rounds compare on the gate block when both have it, else on the derived
numbers, and the ledger says which.

## The gate (judge)
Only rounds on the same held-out split compare: the same twins and inputs (above) AND the same gate.split_key_sha
(twin_train's digest of the held-out steps, segments, objects, scored mask, reward and network sizes, without paths;
for metrics from before the gate block, a digest of provenance.split_key). A different gate.backend than the
champion's is "inconclusive" (not compared: numbers from different simulators); a missing one counts as unknown and
compares as before. Then, with the fingertip-error margin max(REL_MARGIN x the champion's p50, ABS_MARGIN_M):
- task success (k/n, Wilson 95 %) is "worse" when the round's interval lies wholly below the champion's, "better" when
  wholly above, "same" when the rate is not lower, "unclear" when it is lower but the intervals overlap (few held-out
  instances cannot tell), "none" when either has no held-out instance (then the gate is tracking only);
- promoted: fingertip error p50 lower by the margin and success not worse or unclear; or success better and
  fingertip p50 not higher by the margin;
- rejected: success worse, or no gain beyond the margins;
- inconclusive (the champion is kept): fingertip better but success lower within overlapping intervals, or success
  better but fingertip worse.
The first round, and the first round on a new twin set or a changed split, become champion as a baseline ("new data
set, baseline reset"): the old champion's policy cannot be re-measured on the new held-out split here (twin_train has
no evaluate-only mode), so its numbers are not comparable. A round with no held-out fingertip error is never promoted.
Jitter ceiling: whatever the above says, a round is never promoted when its held-out jerk p90 (jitter.jerk_rad_s3_p90
of the compared source) is over JITTER_MAX_RATIO x the champion's, or x the data set's first baseline's (champion.json
baseline_jerk, carried from champion to champion, so jitter cannot creep up 25 % a promotion). Baselines are exempt;
missing on either side: said in why, not gated. On a new twin set, old_twins_check records each run the old champion
also measured, by twin: its held-out fingertip p50 then (the champion's per_run, or its whole run when it trained on
that one twin) and now (this round's per_run); it is said in why and does not block the reset.

## Ledger (<ledger>/ledger.json, augur.twin-improve.v1)
{"schema", "rounds": [...], "stops": [...]}, appended to, never edited. A round: round, dir, started_at, finished_at,
minutes (wall), twins [{path, bytes, mtime}], data_key (digest of the twin paths and inputs), flags, argv,
resumed_from, resume_note, focus, numbers {controller, split, gate?, derived?}, device_used, synthetic (metrics.json's
own "synthetic"), champion_before, decision (promoted | rejected | inconclusive | failed), why, compared_on (gate |
derived | null), baseline_jerk, champion_after, and on a new twin set old_twins_check. dir is relative to the ledger;
twins [{path, sha, bytes}]. Failed: twin_train failed or timed out; "device:" --device cuda asked but it ran elsewhere
(a bare rental without the GPU would otherwise train on the CPU unnoticed); "time-starved:" RL was skipped for time
(no rl policy). Each round folder also gets decision.json. A stop: at, reason (rounds | budget | converged |
trainer_failed | time_starved), detail, rounds_run. <ledger>/champion.json {round, dir (relative), data_key, numbers,
baseline_jerk, since} points at the champion's round folder (a file, not a symlink); it is written before ledger.json.
Nothing is ever deleted: rejected rounds keep their files.

## Stops
--rounds rounds run in this call; --budget-minutes: each round is charged max(its wall time, --minutes-per-round)
(twin_train fills its --minutes with RL), and a round starts only while the charge stays within the budget; converged:
the ledger's last two rounds on these twins were rejected or inconclusive (a failed round, time-starved included, is
skipped: it neither breaks the count nor counts toward it; a re-run without new twins stops at once); trainer_failed /
time_starved: a failed round (exit 1). A round runs in its own session and is killed with its sim workers
TIMEOUT_EXTRA_S past --minutes-per-round, or when this process gets SIGTERM (the server's cancel) or stops; its pid sits
in <round>/trainer.pid meanwhile, and a later call kills a trainer a SIGKILLed one left behind (POSIX). --status
keeps a status JSON ({state, progress, message, stage, round}) fresh every POLL_S while a round trains, as
local/cpu_worker.py's jobs write theirs. The last stdout line is a one-line JSON summary. Self-check:
spatial/service/test_twin_improve.py (a stub trainer; no MuJoCo).

## Constantly improving: the server hook
enqueue_after_twin() is for local/cpu_worker.py to call when a worker twin completes; the suggested patch (cpu_worker.py
and server.py, not applied) is at the end of this file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "local"))
from cpu_worker import last_json, write  # noqa: E402  status and ledger written as the job server's own jobs write theirs

SCHEMA = "augur.twin-improve.v1"
# ponytail: chosen, not measured. The run-to-run spread of held-out p50 under a new seed is unknown; measure it with two
# identical rounds, or gate on a paired per-step bootstrap once metrics.json carries per-step held-out errors.
REL_MARGIN, ABS_MARGIN_M = 0.05, 0.002
JITTER_MAX_RATIO = 1.25  # no jerky policy is ever promoted: held-out jerk p90 at most this x the champion's
POLL_S = 10.0
SYNTH_SEED = 0  # twin_train --synth-seed: fixed across rounds, so its synthetic-variant cache is reused
TIMEOUT_EXTRA_S = 900.0  # a round is killed this long past its --minutes-per-round (loading, eval, video; a hang)
NOT_PROMOTED = ("rejected", "inconclusive")


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()[:16]


def wilson(k, n, z=1.96):
    """As twin_train.wilson (not imported: that module needs numpy and MuJoCo)."""
    if not n:
        return None
    p, den = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / den, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(c - h, 0.0), 3), round(min(c + h, 1.0), 3)]


def file_sha(path) -> str | None:
    path = Path(path) if path else None
    if not path or not path.is_file():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def jerk(nums: dict) -> float | None:
    """Held-out jerk p90 of the round's best source (gate, else derived)."""
    best = nums.get("gate") or nums.get("derived") or {}
    return (best.get("jitter") or {}).get("jerk_rad_s3_p90")


def numbers(metrics: dict) -> dict:
    """The gate's inputs from one round's metrics.json (module docstring, "What the numbers are")."""
    gate, m = metrics.get("gate") or {}, metrics.get("metrics") or {}
    ctrl = gate.get("policy") or ("rl" if m.get("rl") or gate.get("rl") else "bc")
    split = (metrics.get("provenance") or {}).get("split_key")
    out = {"controller": ctrl, "split": gate.get("split_key_sha") or (digest(split) if split is not None else None),
           "backend": gate.get("backend"), "device": gate.get("device")}
    g = gate.get(ctrl)
    if isinstance(g, dict):
        kp, su = g.get("fingertip_error_m") or {}, g.get("task_success") or {}
        out["gate"] = {"kp_p50": kp.get("p50"), "kp_p90": kp.get("p90"), "k": su.get("k"), "n": su.get("n"), "jitter": g.get("jitter"),
                       "kp": "gate.<ctrl>.fingertip_error_m"}
    c = m.get(ctrl) or {}
    val = c.get("val") or {}
    fe, su = val.get("fingertip_error_m") or {}, ((c.get("task") or {}).get("val") or {}).get("success") or {}
    if fe or su:
        out["derived"] = {"kp_p50": fe.get("p50"), "kp_p90": fe.get("p90"), "k": su.get("count"), "n": su.get("of"),
                          "jitter": val.get("jitter"), "kp": "metrics.<ctrl>.val.fingertip_error_m"}
    return out


def success(new: dict, old: dict) -> tuple[str, str]:
    k1, n1, k0, n0 = new.get("k"), new.get("n"), old.get("k"), old.get("n")
    if not n1 or not n0 or k1 is None or k0 is None:
        return "none", "no held-out task instances on one side: gated on tracking"
    w1, w0 = wilson(k1, n1), wilson(k0, n0)
    text = f"held-out task success {k1}/{n1} {w1} vs the champion's {k0}/{n0} {w0} (Wilson 95%)"
    if w1[0] > w0[1]:
        return "better", text + ": higher"
    if w1[1] < w0[0]:
        return "worse", text + ": lower"
    if k1 / n1 >= k0 / n0:
        return "same", text + ": not lower"
    return "unclear", text + ": lower, but the intervals overlap (too few instances to tell)"


def judge(new: dict, old: dict, base_jerk: float | None = None) -> tuple[str, str]:
    """promoted | rejected | inconclusive, and why; new and old from the same source (gate or derived). Never promoted
    when its held-out jerk p90 is over JITTER_MAX_RATIO x the champion's, or x the data set's first baseline's
    (base_jerk), so jitter cannot creep up by 25 % a promotion."""
    decision, why = _rule(new, old)
    j1, j0 = ((x.get("jitter") or {}).get("jerk_rad_s3_p90") for x in (new, old))
    if j1 is None or j0 is None:
        return decision, why + "; jitter: no held-out jerk p90 on one side, not gated"
    cap = JITTER_MAX_RATIO * min(j0, base_jerk if base_jerk is not None else j0)
    over = j1 > cap
    text = (f"held-out jerk p90 {j1:g} vs the champion's {j0:g}" + (f" and the baseline's {base_jerk:g}" if base_jerk is not None else "")
            + f" rad/s^3 (ceiling {JITTER_MAX_RATIO:g}x: {cap:g}, {'over' if over else 'within'})")
    if over and decision == "promoted":
        return "rejected", f"jitter over the ceiling, never promoted: {text}; {why}"
    return decision, f"{why}; {text}"


def _rule(new: dict, old: dict) -> tuple[str, str]:
    a, b = new.get("kp_p50"), old.get("kp_p50")
    if a is None or not math.isfinite(a):
        return "rejected", "no held-out fingertip error (no scored held-out steps)"
    if b is None:
        return "promoted", "the champion has no held-out fingertip error"
    margin = max(REL_MARGIN * b, ABS_MARGIN_M)
    kp = "better" if b - a >= margin else "worse" if a - b >= margin else "same"
    kp_text = f"held-out fingertip error p50 {a * 100:.2f} cm vs the champion's {b * 100:.2f} cm (margin {margin * 100:.2f} cm: {kp})"
    s, s_text = success(new, old)
    why = f"{kp_text}; {s_text}"
    if s == "worse":
        return "rejected", why
    if kp == "better" and s != "unclear":
        return "promoted", why
    if s == "better":
        return ("promoted" if kp == "same" else "inconclusive"), why
    if kp == "better":
        return "inconclusive", why
    return "rejected", "no gain beyond noise: " + why


def decide(nums: dict, champ: dict | None, same_data: bool) -> tuple[str, str, str | None]:
    has = lambda n, s: (n.get(s) or {}).get("kp_p50") is not None  # noqa: E731  a source counts only with its p50
    if not (has(nums, "gate") or has(nums, "derived")):
        return "rejected", "no held-out fingertip error (no scored held-out steps): never promoted", None
    if champ is None:
        return "promoted", "first round: baseline", None
    if not same_data or nums["split"] != champ["numbers"].get("split"):
        what = "new data set (other twins or inputs)" if not same_data else "held-out split changed (twin_train's split_key)"
        return "promoted", (f"{what}, baseline reset: the champion {champ['round']} was measured on another held-out split and "
                            "cannot be re-measured on this one here (twin_train has no evaluate-only mode); it stays in the ledger"), None
    b1, b0 = nums.get("backend"), champ["numbers"].get("backend")
    if b1 and b0 and b1 != b0:  # missing on either side (older metrics): unknown, compared as before
        return "inconclusive", f"not compared: sim backend {b1} vs the champion's {b0} (numbers from different simulators)", None
    src = next((s for s in ("gate", "derived") if has(nums, s) and has(champ["numbers"], s)), None)
    if src is None:
        return "inconclusive", "no numbers in common with the champion (gate vs derived)", None
    return (*judge(nums[src], champ["numbers"][src], champ.get("baseline_jerk")), src)


def per_twin_p50(metrics: dict, ctrl: str) -> dict:
    """Held-out fingertip p50 per twin path: metrics.<ctrl>.per_run, else the whole run's when it trained on one twin."""
    c = (metrics.get("metrics") or {}).get(ctrl) or {}
    p50 = lambda m: (((m or {}).get("val") or {}).get("fingertip_error_m") or {}).get("p50")  # noqa: E731
    if c.get("per_run"):
        return {str(Path(r["twin"]).resolve()): p50(r) for r in c["per_run"]}
    twin = (metrics.get("provenance") or {}).get("twin")
    return {str(Path(twin).resolve()): p50(c)} if isinstance(twin, str) else {}


def old_twins_check(metrics: dict, ctrl: str, champ: dict, champ_dir: Path) -> dict | None:
    """{twin: {before, after}}: the old champion's held-out fingertip p50 on each twin this round also trained on."""
    try:
        before = per_twin_p50(json.loads((champ_dir / "metrics.json").read_text()), champ["numbers"]["controller"])
    except (OSError, ValueError):
        return None
    after = per_twin_p50(metrics, ctrl)
    return {t: {"before": before[t], "after": after[t]} for t in after if t in before} or None


def write_focus(out: Path, champ: dict, champ_dir: Path) -> tuple[Path | None, dict | None]:
    """<round>/focus.json for twin_train --synth-focus (a JSON list of instance ids): the champion's failed
    training-split instances only. Held-out instances are skipped unread (the gate's data must not steer training).
    -> (the file or None, what went in, for the ledger)."""
    try:
        metrics = json.loads((champ_dir / "metrics.json").read_text())
    except (OSError, ValueError):
        return None, None
    ctrl = champ["numbers"]["controller"]
    insts = metrics.get("instances") or []
    outcomes = (((metrics.get("metrics") or {}).get(ctrl) or {}).get("task") or {}).get("per_instance") or []
    failed = []
    for inst, o in zip(insts, outcomes):  # per_instance is in instances' order (id = index)
        if inst.get("val") is not False or o.get("val") is not False:  # held out (or unmarked): never looked at
            continue
        why = next((w for w, bad in (("not grasped", not o.get("grasped")), ("dropped", o.get("dropped")), ("not placed", not o.get("placed")),
                                     ("not upright", not o.get("upright")), ("sim unstable", o.get("sim_unstable"))) if bad), None)
        if why:
            failed.append({"id": inst.get("id"), "name": inst.get("name"), "side": inst.get("side"), "run": inst.get("run", 0), "why": why})
    ids = sorted(f["id"] for f in failed)
    detail = {"from": f"{champ['round']} ({ctrl}), training-split instances only", "ids": ids, "train_failed": failed,
              "stretches": "none: metrics.json has no per-stretch tracking errors"}
    if not ids:
        return None, detail
    (out / "focus.json").write_text(json.dumps(ids), newline="\n")
    return out / "focus.json", detail


def kill_stale(ledger: Path) -> list[int]:
    """Trainers a SIGKILLed earlier call left running in their own sessions (<round>/trainer.pid), killed as groups.
    Only a pid whose command line names that round folder (POSIX /proc), so a reused pid is never hit."""
    killed = []
    for f in ledger.glob("round_*/trainer.pid"):
        try:
            pid = int(f.read_text())
            cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().replace(bytes(1), b" ").decode("utf-8", "replace")
            if os.name == "posix" and str(f.parent) in cmdline:
                os.killpg(pid, signal.SIGKILL)
                killed.append(pid)
        except (OSError, ValueError):
            pass
        f.unlink(missing_ok=True)
    return killed


def kill_tree(proc) -> None:
    """The trainer and its sim worker processes (its own session on POSIX)."""
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGKILL) if hasattr(os, "killpg") else proc.kill()
        except OSError:
            proc.kill()
        proc.wait()


def train(argv: list[str], out: Path, say, timeout_s: float) -> tuple[int, dict]:
    """twin_train in a subprocess (its own session, killed with all its children if this process stops or it runs past
    timeout_s), its output appended to <round>/train.log, its status relayed every POLL_S."""
    deadline = time.monotonic() + timeout_s
    with open(out / "train.log", "a", encoding="utf-8") as log:
        log.write("$ " + " ".join(argv) + "\n")
        log.flush()
        proc = subprocess.Popen(argv, cwd=HERE, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=os.name == "posix")
        (out / "trainer.pid").write_text(str(proc.pid))  # for kill_stale, should this process die by SIGKILL
        try:
            while True:
                try:
                    rc = proc.wait(timeout=max(0.1, min(POLL_S, deadline - time.monotonic())))
                    break
                except subprocess.TimeoutExpired:
                    pass
                if time.monotonic() > deadline:
                    kill_tree(proc)
                    return -9, {"error": f"timeout: twin_train ran past {timeout_s / 60:.1f} min (--minutes-per-round + "
                                         f"{TIMEOUT_EXTRA_S / 60:.1f}); killed", "error_kind": "timeout"}
                try:
                    st = json.loads((out / "train_status.json").read_text())
                except (OSError, ValueError):
                    st = {}
                say(float(st.get("progress") or 0), st.get("message") or "training", st.get("stage"))
        finally:
            kill_tree(proc)  # SIGTERM (a SystemExit here), Ctrl-C or an error: never leave the trainer running
            (out / "trainer.pid").unlink(missing_ok=True)
    with open(out / "train.log", "rb") as f:
        f.seek(max(0, f.seek(0, 2) - (1 << 20)))  # the summary line carries the headline: tens of kB
        text = f.read().decode("utf-8", "replace")
    tail = (text.strip().splitlines() or [""])[-1]
    return rc, last_json(text) or ({"error": tail[:400]} if rc else {})  # no JSON (an argparse error): its last line


def run_round(n: int, ledger: Path, twins: list[str], args, data_key: str, champ: dict | None, say) -> dict:
    name = f"round_{n:03d}"
    out = ledger / name
    out.mkdir(parents=True, exist_ok=True)
    same = champ is not None and champ.get("data_key") == data_key
    champ_dir = ledger / champ["dir"] if champ else None  # relative to the ledger (an absolute one from before still joins)
    resume = champ_dir if same and (champ_dir / "checkpoint.pt").is_file() else None
    note = None if resume else "no champion yet" if champ is None else "fresh: new twins or inputs" if not same \
        else f"fresh: the champion {champ['round']} has no checkpoint.pt (no RL)"
    focus, focus_detail = write_focus(out, champ, champ_dir) if same and args.synth else (None, None)
    trainer = Path(os.environ.get("AUGUR_TWIN_TRAINER") or HERE / "twin_train.py")  # the self-check points this at a stub
    argv = [sys.executable, str(trainer), *twins, str(out), "--minutes", f"{args.minutes_per_round:g}", "--device", args.device,
            "--profile", args.profile, "--reference", args.reference, "--seed", str(n), "--status", str(out / "train_status.json")]
    for flag, value in (("--task", args.task), ("--segments", args.segments), ("--objects", args.objects)):
        argv += [flag, value] if value else []
    argv += (["--randomize"] if args.randomize else []) + (["--gpu-slot-held"] if args.gpu_slot_held else [])
    if args.synth:
        argv += ["--synth", str(args.synth)] + (["--synth-weight", f"{args.synth_weight:g}"] if args.synth_weight is not None else [])
        argv += (["--synth-focus", str(focus)] if focus else []) + ["--synth-seed", str(SYNTH_SEED)]
    started, t0 = time.strftime("%Y-%m-%dT%H:%M:%S"), time.monotonic()
    timeout_s = args.minutes_per_round * 60 + TIMEOUT_EXTRA_S
    rc, summary = train(argv + (["--resume", str(resume)] if resume else []), out, say, timeout_s)
    if rc and "--synth-seed" in argv and "--synth-seed" in str(summary.get("error")):  # an older twin_train: not a flag yet
        del argv[argv.index("--synth-seed"):argv.index("--synth-seed") + 2]
        rc, summary = train(argv + (["--resume", str(resume)] if resume else []), out, say, timeout_s)
    if rc and resume and (summary.get("error_kind") == "resume_refused" or "start fresh" in str(summary.get("error"))):
        note = f"twin_train refused to resume from {champ['round']} ({str(summary.get('error'))[:200]}): trained fresh"
        resume = None
        rc, summary = train(argv, out, say, timeout_s)
    entry = {"round": name, "dir": name, "started_at": started, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
             "minutes": round((time.monotonic() - t0) / 60, 2),
             "twins": [{"path": t, "sha": file_sha(t), "bytes": Path(t).stat().st_size} for t in twins],
             "data_key": data_key, "argv": argv + (["--resume", str(resume)] if resume else []),
             "flags": {k: getattr(args, k) for k in ("minutes_per_round", "device", "gpu_slot_held", "profile", "reference", "task",
                                                     "segments", "objects", "randomize", "synth", "synth_weight")}
             | {"seed": n, "synth_seed": SYNTH_SEED if "--synth-seed" in argv else None},
             "resumed_from": champ["round"] if resume else None, "resume_note": note, "focus": focus_detail,
             "champion_before": champ["round"] if champ else None}
    metrics = None
    if not rc:
        try:
            metrics = json.loads((out / "metrics.json").read_text())
        except (OSError, ValueError) as error:
            summary = {"error": f"no readable metrics.json: {error}"}
    failed = None if metrics is not None else str(summary.get("error") or f"twin_train exited {rc}; see {name}/train.log")[:400]
    if metrics is not None:
        nums = numbers(metrics)
        entry.update(numbers=nums, device_used=metrics.get("device"), synthetic=metrics.get("synthetic"))
        if args.device == "cuda" and metrics.get("device") != "cuda":
            failed = (f"device: --device cuda was asked but twin_train ran on {metrics.get('device')} "
                      f"({str(metrics.get('device_note') or 'no reason given')[:200]})")
        elif nums["controller"] == "bc":  # always --stage both: no RL means the round ran out of time before it
            failed = (f"time-starved: RL was skipped ({(metrics.get('provenance') or {}).get('rl_note') or 'no RL policy in metrics.json'}); "
                      "raise --minutes-per-round")
    if failed:
        entry.update(decision="failed", why=failed, compared_on=None, champion_after=entry["champion_before"])
    else:
        decision, why, src = decide(nums, champ, same)
        if champ is not None and not same and decision == "promoted":  # a new twin set: how did the old twins fare?
            check = old_twins_check(metrics, nums["controller"], champ, champ_dir)
            cm = lambda v: "none" if v is None else f"{v * 100:.2f} cm"  # noqa: E731
            why += ("; old twins' held-out fingertip p50, old champion -> this round (recorded, not gating): "
                    + ", ".join(f"{Path(t).parent.name} {cm(v['before'])} -> {cm(v['after'])}" for t, v in check.items())
                    if check else "; no old twin measured in both (recorded, not gating)")
            entry["old_twins_check"] = check
        # the jitter reference of this data set: the first baseline's jerk, carried by every champion after it
        base_jerk = jerk(nums) if src is None else (champ or {}).get("baseline_jerk")
        entry.update(decision=decision, why=why, compared_on=src, baseline_jerk=base_jerk,
                     champion_after=name if decision == "promoted" else entry["champion_before"])
    write(out / "decision.json", **{k: entry[k] for k in ("round", "decision", "why", "champion_before", "champion_after")})
    return entry


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("ledger", help="ledger folder (ledger.json, champion.json, round_<k>/)")
    p.add_argument("twin", nargs="+", help="worker_twin.json files (one worker, one robot: twin_train joins them)")
    p.add_argument("--rounds", type=int, default=3, help="rounds to run in this call (at most)")
    p.add_argument("--minutes-per-round", type=float, default=20.0, help="twin_train --minutes per round (at most 180)")
    p.add_argument("--budget-minutes", type=float, help="stop before a round would take the charge past this")
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu",
                   help="twin_train --device; a round asked for cuda that ran elsewhere is failed")
    p.add_argument("--gpu-slot-held", action="store_true", help="twin_train --gpu-slot-held (the caller holds the GPU slot)")
    p.add_argument("--profile", choices=("default", "rental"), default="default")
    p.add_argument("--reference", choices=("raw", "cleaned"), default="raw")
    p.add_argument("--task", help="twin_train --task")
    p.add_argument("--segments", help="twin_train --segments (one twin only)")
    p.add_argument("--objects", help="twin_train --objects (one twin only)")
    p.add_argument("--synth", type=int, default=0, help="twin_train --synth N (synthetic demos from the training split)")
    p.add_argument("--synth-weight", type=float, help="twin_train --synth-weight W (with --synth)")
    p.add_argument("--randomize", action="store_true", help="twin_train --randomize (domain randomization in RL)")
    p.add_argument("--status", help="status JSON to keep fresh")
    args = p.parse_args(argv)
    if not 0 < args.minutes_per_round <= 180 or args.rounds < 1:
        p.error("--minutes-per-round must be in (0, 180] and --rounds at least 1")
    if missing := [t for t in args.twin if not Path(t).is_file()]:
        p.error(f"no such twin: {', '.join(missing)}")
    shas = {str(Path(t).resolve()): file_sha(t) for t in args.twin}
    twins = sorted(shas, key=lambda t: (shas[t], t))  # by content: one order on every machine
    ledger = Path(args.ledger).resolve()
    ledger.mkdir(parents=True, exist_ok=True)
    book_path, champ_path = ledger / "ledger.json", ledger / "champion.json"
    book = json.loads(book_path.read_text()) if book_path.is_file() else {"schema": SCHEMA, "rounds": [], "stops": []}
    # by content, not paths, so a ledger copied between machines (laptop <-> rental) keeps its data sets
    data_key = digest({"twins": [shas[t] for t in twins], "reference": args.reference, "profile": args.profile,
                       "segments": file_sha(args.segments), "objects": file_sha(Path(args.objects) / "manifest.json") if args.objects else None})
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # the server's cancel: unwind, so train() kills the trainer
    done, charged, t0 = 0, 0.0, time.monotonic()
    fields = {}

    def status(state, progress, message, stage=None, **extra):
        fields.update(state=state, progress=int(round(min(progress, 99) if state == "running" else progress)), message=message,
                      stage=stage, elapsed_s=round(time.monotonic() - t0), **extra)
        if args.status:
            write(Path(args.status), **fields)
        print(f"[{fields['elapsed_s']:5d} s] {fields['progress']:3d}% {message}", flush=True)

    status("running", 1, f"Improving on {len(twins)} twin(s): ledger {ledger}", "start")
    if stale := kill_stale(ledger):
        status("running", 1, f"Killed trainer(s) {stale} an earlier, killed call left running", "start")
    while True:
        champ = json.loads(champ_path.read_text()) if champ_path.is_file() else None
        streak = 0
        for e in reversed(book["rounds"]):
            if e.get("decision") == "failed":  # a failed round (time-starved, timed out, crashed) measured nothing: skipped
                continue
            if e.get("data_key") != data_key or e.get("decision") not in NOT_PROMOTED:
                break
            streak += 1
        stop = ("rounds", f"{done} round(s) run, --rounds {args.rounds}") if done >= args.rounds else \
            ("converged", f"the last {streak} rounds on these twins were not promoted: champion {champ and champ['round']} stands") if streak >= 2 else \
            ("budget", f"{charged:g} min charged; another round ({args.minutes_per_round:g} min) would pass --budget-minutes "
                       f"{args.budget_minutes:g}") if args.budget_minutes and charged + args.minutes_per_round > args.budget_minutes else None
        if stop:
            break
        n = 1 + max([int(x.name[6:]) for x in ledger.glob("round_*") if x.name[6:].isdigit()] + [0])
        k = done
        say = lambda pct, msg, stage, n=n, k=k: status("running", 100 * (k + pct / 100) / args.rounds,  # noqa: E731
                                                       f"Round {n} ({k + 1} of {args.rounds}): {msg}", stage, round=n)
        say(0, "starting twin_train", "train")
        entry = run_round(n, ledger, twins, args, data_key, champ, say)
        done += 1
        charged += max(entry["minutes"], args.minutes_per_round)
        if entry["decision"] == "promoted":  # before the ledger: a crash between the two leaves no ledger row without its champion
            write(champ_path, round=entry["round"], dir=entry["dir"], data_key=data_key, numbers=entry["numbers"],
                  baseline_jerk=entry.get("baseline_jerk"), since=entry["finished_at"])
        book["rounds"].append(entry)
        write(book_path, **book)
        say(100, f"{entry['decision']}: {entry['why']}", "gate")
        if entry["decision"] == "failed":
            stop = ("time_starved" if entry["why"].startswith("time-starved") else "trainer_failed", entry["why"])
            break
    book["stops"].append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "reason": stop[0], "detail": stop[1], "rounds_run": done})
    write(book_path, **book)
    champ = json.loads(champ_path.read_text()) if champ_path.is_file() else None
    last = book["rounds"][-1] if done else None
    message = (f"{done} round(s); champion {champ['round'] if champ else 'none'}"
               + (f"; last: {last['decision']} ({last['why'][:160]})" if last else "") + f". Stopped: {stop[0]} ({stop[1][:200]})")
    failed = stop[0] in ("trainer_failed", "time_starved")
    status("error" if failed else "complete", 100, message, "done", round=last and int(last["round"][6:]))
    print(json.dumps({"ok": not failed, "ledger": str(ledger), "champion": champ and champ["round"], "rounds_run": done,
                      "stop": {"reason": stop[0], "detail": stop[1]}, "last": last and {k: last[k] for k in ("round", "decision", "why")},
                      "message": message}))
    return 1 if failed else 0


# ---- the server hook ----------------------------------------------------------------------------------------
def same_task_twins(bucket: Path, twin_job_id: str) -> tuple[str, Path | None, list[Path]]:
    """Every finished worker twin (worker-twins/<id>/status.json complete) whose capture has the same task label
    (captures/<id>/capture.json label.task, case and spaces ignored) and whose robot matches (robot.model, robot.scale,
    robot.pivot_m, body.neck_height_m: twin_train refuses a mixed set), sorted by job id; and that task's ledger folder,
    <bucket>/twin-ledgers/<task>-<robot model>. A twin whose capture has no task label: ("", None, [])."""
    def task_of(folder: Path) -> str:
        capture = json.loads((folder / "request.json").read_text())["capture_id"]
        label = json.loads((bucket / "captures" / capture / "capture.json").read_text()).get("label") or {}
        return " ".join(str(label.get("task") or "").lower().split())

    def robot_of(folder: Path) -> list:
        twin = json.loads((folder / "worker_twin.json").read_text())
        robot = twin.get("robot") or {}
        return [robot.get("model"), robot.get("scale"), robot.get("pivot_m"), (twin.get("body") or {}).get("neck_height_m")]

    me = bucket / "worker-twins" / twin_job_id
    task = task_of(me)
    if not task:
        return "", None, []
    robot, found = robot_of(me), []
    for folder in sorted((bucket / "worker-twins").iterdir()):
        try:
            if json.loads((folder / "status.json").read_text()).get("state") == "complete" and task_of(folder) == task \
                    and robot_of(folder) == robot:
                found.append(folder / "worker_twin.json")
        except (OSError, ValueError, KeyError, TypeError):
            continue
    slug = re.sub(r"[^a-z0-9]+", "-", f"{task[:48]} {robot[0] or 'robot'}".lower()).strip("-")
    return task, bucket / "twin-ledgers" / slug, found


def enqueue_after_twin(twin_job_id: str) -> str:
    """For local/cpu_worker.py when a worker twin completes: when AUGUR_TWIN_IMPROVE_MINUTES is set (off by default: it
    spends compute unasked), ask the server (AUGUR_URL) for one twin_improve job on that twin's task. Never raises;
    returns what it did, for the job's log."""
    minutes = os.environ.get("AUGUR_TWIN_IMPROVE_MINUTES")
    if not minutes:
        return "off (AUGUR_TWIN_IMPROVE_MINUTES is not set)"
    key = os.environ.get("AUGUR_API_KEY")
    try:
        request = urllib.request.Request(os.environ.get("AUGUR_URL", "http://127.0.0.1:8787") + "/jobs/twin_improve",
                                         data=json.dumps({"request": {"twin_job_id": twin_job_id, "minutes": float(minutes)}}).encode(),
                                         headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})})
        return "queued twin_improve job " + json.load(urllib.request.urlopen(request, timeout=30))["job_id"]
    except Exception as error:  # noqa: BLE001  a twin is finished whether or not its improvement round is queued
        return f"not queued: {type(error).__name__}: {error}"[:300]


# SUGGESTED PATCH (not applied; for review). Wires "a worker twin finished -> one gated improvement round on every
# finished twin of the same task and robot". One round per job (--rounds 1): the ledger's convergence rule stops
# spending once two rounds in a row on the same twins were not promoted, and a new twin (a new data set) starts again.
#
# local/server.py KINDS (main lane, one job at a time, so no two rounds write one ledger at once):
#     "twin_improve": dict(argv=[str(HERE / "cpu_worker.py")], cwd=HERE, prefix="twin-improve/{id}",
#                          status_key="state", cancel_marker=False, timeout=14400, env={}, extra=["twin-ledgers/**/*"]),
# local/server.py prepare(), beside twin_train (paths never come from the request):
#     if kind == "twin_improve":
#         twin = str(request.get("twin_job_id", ""))
#         if not JOB_RE.fullmatch(twin) or not blob(f"worker-twins/{twin}/worker_twin.json").path.is_file():
#             raise ApiError(400, "twin_job_id must be a finished worker twin")
#         minutes = request.get("minutes", 20)
#         if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not 1 <= minutes <= 180:
#             raise ApiError(400, "minutes: 1 to 180")
#         payload = {"tool": "twin_improve", "twin_job_id": twin, "minutes": minutes, "job_id": job_id, "created_at": now}
#         return kind, {f"twin-improve/{job_id}/request.json": payload}
#     and restore_jobs' prefix-to-kind mapping: `if prefix.startswith("twin-improve"): return "twin_improve"`.
# local/cpu_worker.py main(): add root / "twin-improve" / job_id to the folders `me` is looked up in, then
#     elif task == "twin_improve":
#         sys.path.insert(0, str(HERE.parent / "spatial" / "service"))
#         import twin_improve
#         label, ledger, twins = twin_improve.same_task_twins(root, request["twin_job_id"])
#         if not twins:
#             state("complete", 100, "Nothing to improve: this twin's capture has no task label")
#             return 0
#         argv = [python, str(HERE.parent / "spatial" / "service" / "twin_improve.py"), str(ledger), *map(str, twins),
#                 "--rounds", "1", "--minutes-per-round", str(request.get("minutes", 20)), "--task", label,
#                 "--device", "cuda", "--status", str(me / "improve_status.json")]
#         shown["device"] = "cuda"  # twin_train takes the GPU slot itself, or trains on the CPU and says why
#         doing = f"Improving the robot policy for '{label}' on {len(twins)} twin(s): one gated round"
#   in the env block: `if task == "twin_improve": env.pop("CUDA_VISIBLE_DEVICES")`; in beat(): treat "twin_improve"
#   like "twin_train", relaying me / "improve_status.json"; at the end:
#     elif task == "twin_improve":
#         state("complete", 100, summary.get("message") or "Improvement round finished", summary=summary)
#   and the hook, in the worker_twin branch right after its state("complete", ...):
#         sys.path.insert(0, str(HERE.parent / "spatial" / "service"))
#         import twin_improve
#         sys.stdout.write(f"Improvement round: {twin_improve.enqueue_after_twin(job_id)}\n")
# Turn it on with AUGUR_TWIN_IMPROVE_MINUTES=20 in local/.env. Two twins of one task finishing close together queue two
# jobs; the second continues the first's champion (or stops as converged). A 409 in prepare() for a queued twin_improve
# job on the same task would drop the duplicate.

if __name__ == "__main__":
    sys.exit(main())
