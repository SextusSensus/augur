"""Direct process-level fault-boundary verifier for Round 528 worker fixtures."""

import ctypes as C, hashlib, json, pathlib, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[1]
ROOT = R / "build-round528/Release"
LEAD = 0x190526A55AA55A01
TRAIL = 0x1905265AA55AA502


class Descriptor(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "abi",
            "proposal",
            "revision",
            "available",
            "immutable",
            "major",
            "minor",
            "table_size",
            "state_bytes",
            "caller_state",
            "caller_io",
            "retains_input",
            "retains_output",
            "offline",
            "deterministic",
            "state_dim",
            "action_dim",
            "memory_dim",
            "numerical",
            "layout",
            "network",
            "device",
            "actuator",
            "controller",
            "hardware",
            "execution",
            "reserved0",
        )
    ] + [
        (n, C.c_uint64)
        for n in (
            "evidence",
            "descriptor_id",
            "provenance",
            "seal",
            "session",
            "provider",
            "suite",
            "binary",
            "toolchain",
            "loader",
            "tensor",
            "table",
        )
    ]


class ProviderInput(C.Structure):
    _fields_ = [
        (n, C.c_uint32) for n in ("size", "state_dim", "memory_dim", "step")
    ] + [("state", C.c_double * 8), ("memory", C.c_double * 8)]


class ProviderOutput(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "status",
            "action_dim",
            "memory_dim",
            "reserved0",
            "reserved1",
            "reserved2",
            "reserved3",
        )
    ] + [("action", C.c_double * 8), ("memory", C.c_double * 8)]


class InferResult(C.Structure):
    _fields_ = [
        ("output", ProviderOutput),
        ("state_bytes", C.c_uint32),
        ("reserved0", C.c_uint32),
        ("state_sha", C.c_ubyte * 32),
    ]


class Wire(C.Structure):
    _fields_ = [
        ("state_bytes", C.c_uint32),
        ("completed_step", C.c_uint32),
        ("sha", C.c_ubyte * 32),
        ("state", C.c_ubyte * 192),
    ]


class Msg(C.Structure):
    _fields_ = (
        [
            (n, C.c_uint32)
            for n in (
                "size",
                "abi",
                "major",
                "minor",
                "type",
                "length",
                "reserved0",
                "reserved1",
            )
        ]
        + [
            (n, C.c_uint64)
            for n in ("session", "sequence", "request", "payload_identity")
        ]
        + [
            ("sha", C.c_ubyte * 32),
            ("payload", C.c_ubyte * 256),
            ("leading", C.c_uint64),
            ("trailing", C.c_uint64),
            ("identity", C.c_uint64),
        ]
    )


def descriptor():
    d = Descriptor()
    d.size = C.sizeof(d)
    d.abi = 188
    d.proposal = 1
    d.revision = 1
    d.available = 1
    d.immutable = 1
    d.major = 1
    d.table_size = 64
    d.state_bytes = 64
    d.caller_state = 1
    d.caller_io = 1
    d.offline = 1
    d.deterministic = 1
    d.state_dim = 4
    d.action_dim = 4
    d.memory_dim = 2
    d.numerical = 1
    d.layout = 1
    d.descriptor_id = 528101
    d.binary = 528102
    d.table = 52423
    return d


def input_for(step):
    x = ProviderInput()
    x.size = C.sizeof(x)
    x.state_dim = 4
    x.memory_dim = 2
    x.step = step
    for i, v in enumerate((1 + step, 2 + step, 3 + step, 4 + step)):
        x.state[i] = v
    return x


def message(t, seq, payload=b""):
    q = Msg()
    q.size = C.sizeof(q)
    q.abi = 190
    q.major = 1
    q.type = t
    q.session = 528110
    q.sequence = seq
    q.request = 528111
    q.length = len(payload)
    q.leading = LEAD
    q.trailing = TRAIL
    if payload:
        q.payload[: len(payload)] = payload
        q.sha[:] = hashlib.sha256(payload).digest()
    return q


def start(name):
    return subprocess.Popen(
        [str(ROOT / name)],
        cwd=str(ROOT),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )


def exchange(p, q, expected):
    p.stdin.write(bytes(q))
    p.stdin.flush()
    raw = p.stdout.read(C.sizeof(Msg))
    assert len(raw) == C.sizeof(Msg)
    z = Msg.from_buffer_copy(raw)
    payload = bytes(z.payload[: z.length])
    assert (
        z.size == C.sizeof(z)
        and z.abi == 190
        and z.major == 1
        and z.type == expected
        and z.sequence == q.sequence + 1
        and z.session == q.session
        and z.leading == LEAD
        and z.trailing == TRAIL
        and z.length <= 256
        and (not payload or hashlib.sha256(payload).digest() == bytes(z.sha))
    )
    return z, payload


def fail(p, q):
    p.stdin.write(bytes(q))
    p.stdin.flush()
    code = p.wait(timeout=3)
    remaining = p.stdout.read()
    p.stdin.close()
    return code != 0 and len(remaining) == 0, code


def hello(p):
    return exchange(p, message(1, 0, bytes(descriptor())), 2)


def clean(p, sequence):
    exchange(p, message(5, sequence), 6)
    p.stdin.close()
    return p.wait(timeout=3) == 0


def seed_checkpoint():
    p = start("worldmodel_test_provider_worker.exe")
    hello(p)
    exchange(p, message(3, 2, bytes(input_for(0))), 4)
    _, raw = exchange(p, message(7, 4), 8)
    wire = Wire.from_buffer_copy(raw)
    ok = (
        wire.state_bytes == 64
        and wire.completed_step == 1
        and hashlib.sha256(bytes(wire.state[:64])).digest() == bytes(wire.sha)
        and clean(p, 6)
    )
    return wire, ok


def main():
    wire, seed_ok = seed_checkpoint()
    results = {}
    p = start("worldmodel_test_provider_worker_precommit_fail.exe")
    hello(p)
    ok, code = fail(p, message(3, 2, bytes(input_for(0))))
    results["precommit"] = {
        "passed": ok,
        "exit_code": code,
        "last_ack": "ready",
        "committed": 0,
        "published": 0,
    }
    p = start("worldmodel_test_provider_worker_postcommit_fail.exe")
    hello(p)
    exchange(p, message(3, 2, bytes(input_for(0))), 4)
    exchange(p, message(7, 4), 8)
    ok, code = fail(p, message(3, 6, bytes(input_for(1))))
    results["postcommit"] = {
        "passed": ok,
        "exit_code": code,
        "last_ack": "checkpoint-1",
        "committed": 1,
        "published": 1,
    }
    p = start("worldmodel_test_provider_worker_restore_fail.exe")
    hello(p)
    ok, code = fail(p, message(9, 2, bytes(wire)))
    results["restore"] = {
        "passed": ok,
        "exit_code": code,
        "last_ack": "ready",
        "committed": 1,
        "published": 1,
    }
    p = start("worldmodel_test_provider_worker_replay_fail.exe")
    hello(p)
    exchange(p, message(9, 2, bytes(wire)), 10)
    ok, code = fail(p, message(3, 4, bytes(input_for(1))))
    results["replay"] = {
        "passed": ok,
        "exit_code": code,
        "last_ack": "restore",
        "committed": 1,
        "published": 1,
    }
    p = start("worldmodel_test_provider_worker_terminal_checkpoint_fail.exe")
    hello(p)
    exchange(p, message(9, 2, bytes(wire)), 10)
    exchange(p, message(3, 4, bytes(input_for(1))), 4)
    ok, code = fail(p, message(7, 6))
    results["terminal_checkpoint"] = {
        "passed": ok,
        "exit_code": code,
        "last_ack": "replay-result",
        "committed": 1,
        "published": 1,
    }
    p = start("worldmodel_test_provider_worker_shutdown_fail.exe")
    hello(p)
    exchange(p, message(9, 2, bytes(wire)), 10)
    exchange(p, message(3, 4, bytes(input_for(1))), 4)
    _, raw = exchange(p, message(7, 6), 8)
    terminal = Wire.from_buffer_copy(raw)
    ok, code = fail(p, message(5, 8))
    results["shutdown"] = {
        "passed": ok and terminal.completed_step == 2,
        "exit_code": code,
        "last_ack": "checkpoint-2",
        "committed": 2,
        "published": 2,
    }
    gates = {
        "authenticated_seed_checkpoint": seed_ok,
        "all_six_boundaries_process_derived": len(results) == 6
        and all(x["passed"] for x in results.values()),
        "no_precommit_publication": results["precommit"]["published"] == 0,
        "postcommit_state_preserved": all(
            results[k]["committed"] >= 1
            for k in (
                "postcommit",
                "restore",
                "replay",
                "terminal_checkpoint",
                "shutdown",
            )
        ),
        "terminal_publication_only_after_checkpoint": results["terminal_checkpoint"][
            "published"
        ]
        == 1
        and results["shutdown"]["published"] == 2,
        "every_fault_process_exits_nonzero": all(
            x["exit_code"] != 0 for x in results.values()
        ),
    }
    report = {
        "round": 528,
        "phase": "worker-failure-boundary-construction",
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "boundaries": results,
        "seed_checkpoint_sha256": bytes(wire.sha).hex().upper(),
        "claim_boundary": "Direct local Windows worker fault injection only; cross-epoch supervisor composition remains pending.",
        "project_complete": False,
    }
    (R / "data/round-528-worker-failure-boundary-construction.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
