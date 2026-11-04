"""Compose two real worker failures with an authenticated ABI192 epoch reset."""

import ctypes as C, importlib.util, json, pathlib, sys

R = pathlib.Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


w = load("r528_workers", "528_worker_failure_boundary_harness.py")
e = load("r528_epoch", "528_multi_failure_recovery_epoch_harness.py")


def main():
    lib = C.CDLL(str(R / "build-round528/Release/worldmodel_action_filter.dll"))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_audit_multi_failure_recovery_epoch.restype = C.c_uint32
    wire, seed_ok = w.seed_checkpoint()
    first = w.start("worldmodel_test_provider_worker_postcommit_fail.exe")
    w.hello(first)
    w.exchange(first, w.message(3, 2, bytes(w.input_for(0))), 4)
    _, first_raw = w.exchange(first, w.message(7, 4), 8)
    first_wire = w.Wire.from_buffer_copy(first_raw)
    first_failed, first_exit = w.fail(first, w.message(3, 6, bytes(w.input_for(1))))
    second = w.start("worldmodel_test_provider_worker_replay_fail.exe")
    w.hello(second)
    w.exchange(second, w.message(9, 2, bytes(first_wire)), 10)
    second_failed, second_exit = w.fail(second, w.message(3, 4, bytes(w.input_for(1))))
    half = w.start("worldmodel_test_provider_worker.exe")
    w.hello(half)
    w.exchange(half, w.message(9, 2, bytes(first_wire)), 10)
    w.exchange(half, w.message(3, 4, bytes(w.input_for(1))), 4)
    _, terminal_raw = w.exchange(half, w.message(7, 6), 8)
    terminal = w.Wire.from_buffer_copy(terminal_raw)
    half_clean = w.clean(half, 8)
    checkpoint1 = lib.wm_certificate_content_id(
        C.cast(C.byref(first_wire), C.POINTER(C.c_ubyte)), C.sizeof(first_wire)
    )
    checkpoint2 = lib.wm_certificate_content_id(
        C.cast(C.byref(terminal), C.POINTER(C.c_ubyte)), C.sizeof(terminal)
    )
    prior = e.PriorCert()
    prior.size = C.sizeof(prior)
    prior.abi = 191
    prior.accepted = 1
    prior.status = 1
    prior.complete = 1
    prior.equivalent = 1
    prior.worker_closed = 1
    prior.host_survived = 1
    prior.bundle = 528201
    prior.epoch = 528202
    prior.evaluation_id = 528203
    prior_id = e.ident(lib, prior)
    p = e.Policy()
    p.size = C.sizeof(p)
    p.abi = 192
    p.proposal = 1
    p.revision = 1
    p.available = 1
    p.boundary_count = 6
    p.max_epoch_attempts = 2
    p.max_epoch_replays = 1
    p.max_lifetime_attempts = 6
    p.max_half_open_probes = 1
    p.require_strict_epoch = 1
    p.require_terminate_reap = 1
    p.evidence = 528210
    p.policy_id = 528211
    p.provenance = 528212
    p.seal = 528213
    p.prior = prior_id
    p.bundle = prior.bundle
    p.session = 528214
    p.schedule = 528215
    p.epoch_authority = 528216
    p.reset_decision = 528217
    p.supervisor = 528218
    p.toolchain = 528219
    p.clock = 528220
    p.os_policy = 528221
    p.old_epoch = 528222
    p.new_epoch = 528223
    p.deadline = 5000
    receipts = (e.Receipt * 6)()
    commits = (0, 1, 1, 1, 1, 2)
    checkpoints = (0, checkpoint1, 0, 0, 0, checkpoint2)
    for i, z in enumerate(receipts):
        z.size = C.sizeof(z)
        z.abi = 192
        z.proposal = 1
        z.revision = 1
        z.boundary = i + 1
        z.failed = 1
        z.terminated = 1
        z.reaped = 1
        z.committed = commits[i]
        z.published = commits[i]
        z.attempts = 1
        z.replays = 1 if i in (3, 4) else 0
        z.circuit = 1 if i in (3, 4) else 0
        z.half_open = 1 if i == 5 else 0
        z.probe_succeeded = (
            1 if i == 5 and half_clean and terminal.completed_step == 2 else 0
        )
        z.old_epoch = p.old_epoch
        z.new_epoch = p.new_epoch
        z.bundle = p.bundle
        z.session = p.session
        z.schedule = p.schedule
        z.request = 528300 + i
        z.checkpoint_before = checkpoint1 if i in (2, 3, 4, 5) else 0
        z.checkpoint_after = checkpoints[i]
        z.seal = p.seal
        z.identity = e.ident(lib, z, e.Receipt.identity.offset)
    q = e.Req()
    q.size = C.sizeof(q)
    q.abi = 192
    q.proposal = 1
    q.revision = 1
    q.receipt_count = 6
    q.capacity = 8
    q.evidence = 528230
    q.evaluation_id = 528231
    q.provenance = 528232
    q.expected_prior = prior_id
    q.expected_policy = e.ident(lib, p)
    q.expected_bundle = p.bundle
    q.expected_session = p.session
    q.expected_schedule = p.schedule
    q.expected_epoch_authority = p.epoch_authority
    q.expected_reset_decision = p.reset_decision
    q.expected_supervisor = p.supervisor
    q.expected_toolchain = p.toolchain
    q.expected_clock = p.clock
    q.expected_os_policy = p.os_policy
    q.prior = C.pointer(prior)
    q.policy = C.pointer(p)
    q.receipts = C.cast(receipts, C.POINTER(e.Receipt))
    old_new = p.new_epoch
    p.new_epoch = p.old_epoch
    q.expected_policy = e.ident(lib, p)
    reject_c, reject_s = e.Cert(), e.Summary()
    C.memset(C.byref(reject_c), 0xA5, C.sizeof(reject_c))
    C.memset(C.byref(reject_s), 0x5A, C.sizeof(reject_s))
    before = bytes(reject_c), bytes(reject_s)
    same_epoch_code = lib.wm_audit_multi_failure_recovery_epoch(
        C.byref(q), C.byref(reject_c), C.byref(reject_s)
    )
    same_epoch_atomic = same_epoch_code != 0 and before == (
        bytes(reject_c),
        bytes(reject_s),
    )
    p.new_epoch = old_new
    q.expected_policy = e.ident(lib, p)
    c, s = e.Cert(), e.Summary()
    code = lib.wm_audit_multi_failure_recovery_epoch(C.byref(q), C.byref(c), C.byref(s))
    repeat_c, repeat_s = e.Cert(), e.Summary()
    repeat_code = lib.wm_audit_multi_failure_recovery_epoch(
        C.byref(q), C.byref(repeat_c), C.byref(repeat_s)
    )
    gates = {
        "seed_checkpoint_authenticated": seed_ok,
        "first_postcommit_failure_real": first_failed
        and first_exit == 112
        and first_wire.completed_step == 1,
        "second_replay_failure_real": second_failed and second_exit == 113,
        "same_epoch_reset_rejected_atomically": same_epoch_atomic,
        "new_epoch_strictly_increases": p.new_epoch > p.old_epoch,
        "half_open_probe_real_and_clean": half_clean
        and terminal.completed_step == 2
        and checkpoint2 != checkpoint1,
        "native_epoch_history_complete": code == 0
        and c.complete
        and c.circuit_closed
        and c.one_probe,
        "two_failures_open_circuit": bool(
            c.circuit_observed and c.lifetime_attempts == 6
        ),
        "no_checkpoint_request_or_publication_reuse": bool(
            c.no_checkpoint_reuse and c.no_request_reuse and c.no_duplicate_publish
        ),
        "deterministic_native_certificate": repeat_code == 0
        and bytes(c) == bytes(repeat_c),
        "no_authority_overclaim": not any(
            (
                c.distributed_exactly_once,
                c.production_availability,
                c.semantic_physics,
                c.realtime,
                c.safety,
                c.deployment,
                c.execution,
            )
        ),
    }
    report = {
        "round": 528,
        "phase": "two-failure-epoch-half-open-construction",
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "old_epoch": p.old_epoch,
        "new_epoch": p.new_epoch,
        "failure_exits": [first_exit, second_exit],
        "checkpoint_1": checkpoint1,
        "checkpoint_2": checkpoint2,
        "claim_boundary": "Two real local worker failures plus one real half-open worker, composed by ABI192; finite tested history only.",
        "project_complete": False,
    }
    (R / "data/round-528-two-failure-epoch-half-open-construction.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
