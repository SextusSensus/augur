"""Structural construction verifier for ABI192 recovery epoch evidence."""

import ctypes as C, json, pathlib, sys

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round528/Release/worldmodel_action_filter.dll"


class PriorCheckpoint(C.Structure):
    _fields_ = (
        [
            (n, C.c_uint32)
            for n in (
                "size",
                "abi",
                "proposal",
                "revision",
                "state_bytes",
                "completed_step",
                "committed",
                "immutable",
                "reserved0",
                "reserved1",
                "reserved2",
                "reserved3",
            )
        ]
        + [
            (n, C.c_uint64)
            for n in (
                "checkpoint_id",
                "session",
                "epoch",
                "bundle",
                "worker",
                "logical_request",
                "previous",
                "state_identity",
                "seal",
            )
        ]
        + [("sha", C.c_ubyte * 32), ("state", C.c_ubyte * 256)]
    )


class PriorEvent(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "sequence",
            "event",
            "attempt",
            "step",
            "succeeded",
            "published",
            "reserved0",
            "reserved1",
        )
    ] + [
        (n, C.c_uint64) for n in ("epoch", "logical_request", "checkpoint", "identity")
    ]


PRIOR_U32 = (
    "size",
    "abi",
    "accepted",
    "status",
    "complete",
    "abstained",
    "revision",
    "reason",
    "target",
    "event_count",
    "attempts",
    "replays",
    "checkpoint_count",
    "published_count",
    "predecessor",
    "identity",
    "policy_valid",
    "checkpoint_schema",
    "initial_checkpoint",
    "publish_denied",
    "terminate_order",
    "reap_order",
    "checkpoint_export",
    "checkpoint_chain",
    "restore",
    "idempotency",
    "replay_bound",
    "step_order",
    "no_duplicate_commit",
    "no_duplicate_publish",
    "no_skipped",
    "uninterrupted",
    "recovered",
    "equivalent",
    "circuit_open",
    "deadline",
    "backoff",
    "worker_closed",
    "host_survived",
    "distributed_exactly_once",
    "production_availability",
    "trained_quality",
    "semantic_physics",
    "causal",
    "realtime",
    "safety",
    "deployment",
    "controller",
    "runtime",
    "model_loaded",
    "hardware",
    "execution",
    "policy",
    "safety_authorized",
    "network",
    "device",
    "actuator",
    "reserved0",
    "reserved1",
)
PRIOR_U64 = (
    "evidence",
    "evaluation_id",
    "provenance",
    "process_certificate",
    "process_evaluation",
    "policy_identity",
    "policy_id",
    "bundle",
    "checkpoint_schema_identity",
    "supervisor",
    "toolchain",
    "clock",
    "os_policy",
    "epoch",
    "initial_checkpoint_identity",
    "terminal_checkpoint_identity",
    "first_request",
    "second_request",
    "elapsed_ms",
    "seal",
)


class PriorCert(C.Structure):
    _fields_ = (
        [(n, C.c_uint32) for n in PRIOR_U32]
        + [(n, C.c_uint64) for n in PRIOR_U64]
        + [("terminal_checkpoint", PriorCheckpoint), ("events", PriorEvent * 16)]
    )


class Receipt(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "abi",
            "proposal",
            "revision",
            "boundary",
            "failed",
            "terminated",
            "reaped",
            "committed",
            "published",
            "attempts",
            "replays",
            "circuit",
            "half_open",
            "probe_succeeded",
            "reserved0",
        )
    ] + [
        (n, C.c_uint64)
        for n in (
            "old_epoch",
            "new_epoch",
            "bundle",
            "session",
            "schedule",
            "request",
            "checkpoint_before",
            "checkpoint_after",
            "identity",
            "seal",
        )
    ]


class Policy(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "abi",
            "proposal",
            "revision",
            "available",
            "boundary_count",
            "max_epoch_attempts",
            "max_epoch_replays",
            "max_lifetime_attempts",
            "max_half_open_probes",
            "require_strict_epoch",
            "require_terminate_reap",
            "network",
            "device",
            "actuator",
            "controller",
            "hardware",
            "execution",
            "reserved0",
            "reserved1",
            "reserved2",
        )
    ] + [
        (n, C.c_uint64)
        for n in (
            "evidence",
            "policy_id",
            "provenance",
            "seal",
            "prior",
            "bundle",
            "session",
            "schedule",
            "epoch_authority",
            "reset_decision",
            "supervisor",
            "toolchain",
            "clock",
            "os_policy",
            "old_epoch",
            "new_epoch",
            "deadline",
        )
    ]


class Req(C.Structure):
    _fields_ = (
        [
            (n, C.c_uint32)
            for n in (
                "size",
                "abi",
                "proposal",
                "revision",
                "receipt_count",
                "capacity",
                "reserved0",
                "reserved1",
            )
        ]
        + [
            (n, C.c_uint64)
            for n in (
                "evidence",
                "evaluation_id",
                "provenance",
                "expected_prior",
                "expected_policy",
                "expected_bundle",
                "expected_session",
                "expected_schedule",
                "expected_epoch_authority",
                "expected_reset_decision",
                "expected_supervisor",
                "expected_toolchain",
                "expected_clock",
                "expected_os_policy",
            )
        ]
        + [
            ("prior", C.POINTER(PriorCert)),
            ("policy", C.POINTER(Policy)),
            ("receipts", C.POINTER(Receipt)),
        ]
    )


CU32 = (
    "size",
    "abi",
    "accepted",
    "status",
    "complete",
    "abstained",
    "revision",
    "reason",
    "boundary_count",
    "receipt_count",
    "predecessor",
    "identity_consistent",
    "policy_valid",
    "schedule_complete",
    "boundary_order",
    "commit_publish",
    "terminate_reap",
    "epoch_budget",
    "lifetime_budget",
    "circuit_observed",
    "same_epoch_rejected",
    "reset_authenticated",
    "strict_epoch",
    "one_probe",
    "probe_checkpoint",
    "probe_equivalent",
    "circuit_closed",
    "no_checkpoint_reuse",
    "no_request_reuse",
    "no_duplicate_commit",
    "no_duplicate_publish",
    "no_skipped",
    "deterministic_receipts",
    "host_survived",
    "distributed_exactly_once",
    "production_availability",
    "semantic_physics",
    "realtime",
    "safety",
    "deployment",
    "execution",
    "network",
    "device",
    "actuator",
    "reserved0",
    "reserved1",
)
CU64 = (
    "evidence",
    "evaluation_id",
    "provenance",
    "prior_identity",
    "policy_identity",
    "policy_id",
    "bundle",
    "session",
    "schedule",
    "epoch_authority",
    "reset_decision",
    "supervisor",
    "toolchain",
    "clock",
    "os_policy",
    "old_epoch",
    "new_epoch",
    "lifetime_attempts",
    "lifetime_replays",
    "first_checkpoint",
    "terminal_checkpoint",
    "seal",
)


class Cert(C.Structure):
    _fields_ = (
        [(n, C.c_uint32) for n in CU32]
        + [(n, C.c_uint64) for n in CU64]
        + [("receipts", Receipt * 8)]
    )


SU32 = (
    "size",
    "abi",
    "status",
    "accepted",
    "complete",
    "abstained",
    "proposal",
    "reason",
    "boundary_count",
    "receipt_count",
    "schedule_complete",
    "commit_publish",
    "terminate_reap",
    "epoch_budget",
    "lifetime_budget",
    "circuit_observed",
    "reset_authenticated",
    "strict_epoch",
    "one_probe",
    "circuit_closed",
    "no_checkpoint_reuse",
    "no_request_reuse",
    "no_duplicate_commit",
    "no_duplicate_publish",
    "no_skipped",
    "host_survived",
    "production_availability",
    "safety",
    "deployment",
    "execution",
)


class Summary(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in SU32] + [
        (n, C.c_uint64)
        for n in (
            "evaluation_id",
            "policy_id",
            "old_epoch",
            "new_epoch",
            "lifetime_attempts",
            "terminal_checkpoint",
        )
    ]


def ident(lib, v, n=None):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(v), C.POINTER(C.c_ubyte)), n or C.sizeof(v)
    )


def clone(v):
    return type(v).from_buffer_copy(bytes(v))


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_audit_multi_failure_recovery_epoch.restype = C.c_uint32
    prior = PriorCert()
    prior.size = C.sizeof(prior)
    prior.abi = 191
    prior.accepted = 1
    prior.status = 1
    prior.complete = 1
    prior.equivalent = 1
    prior.worker_closed = 1
    prior.host_survived = 1
    prior.bundle = 52801
    prior.epoch = 52802
    prior.evaluation_id = 52803
    prior_id = ident(lib, prior)
    p = Policy()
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
    p.evidence = 52810
    p.policy_id = 52811
    p.provenance = 52812
    p.seal = 52813
    p.prior = prior_id
    p.bundle = 52801
    p.session = 52814
    p.schedule = 52815
    p.epoch_authority = 52816
    p.reset_decision = 52817
    p.supervisor = 52818
    p.toolchain = 52819
    p.clock = 52820
    p.os_policy = 52821
    p.old_epoch = 52822
    p.new_epoch = 52823
    p.deadline = 5000
    receipts = (Receipt * 6)()
    commits = (0, 1, 1, 1, 2, 2)
    publishes = (0, 1, 1, 1, 2, 2)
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
        z.published = publishes[i]
        z.attempts = 1
        z.replays = 1 if i in (3, 4) else 0
        z.circuit = 1 if i in (3, 4) else 0
        z.half_open = 1 if i == 5 else 0
        z.probe_succeeded = 1 if i == 5 else 0
        z.old_epoch = p.old_epoch
        z.new_epoch = p.new_epoch
        z.bundle = p.bundle
        z.session = p.session
        z.schedule = p.schedule
        z.request = 52900 + i
        z.checkpoint_before = 0 if i == 0 else 53000 + i
        z.checkpoint_after = 0 if i == 0 else 53100 + i
        z.seal = p.seal
        z.identity = ident(lib, z, Receipt.identity.offset)
    q = Req()
    q.size = C.sizeof(q)
    q.abi = 192
    q.proposal = 1
    q.revision = 1
    q.receipt_count = 6
    q.capacity = 8
    q.evidence = 52830
    q.evaluation_id = 52831
    q.provenance = 52832
    q.expected_prior = prior_id
    q.expected_policy = ident(lib, p)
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
    q.receipts = C.cast(receipts, C.POINTER(Receipt))

    def invoke():
        c, s = Cert(), Summary()
        code = lib.wm_audit_multi_failure_recovery_epoch(
            C.byref(q), C.byref(c), C.byref(s)
        )
        return code, c, s

    code, c, s = invoke()
    controls = {}

    def abstain(label, index, field, value, reason=4):
        original = clone(receipts[index])
        setattr(receipts[index], field, value)
        receipts[index].identity = ident(lib, receipts[index], Receipt.identity.offset)
        x, y, _ = invoke()
        controls[label] = x == 0 and y.abstained and y.reason == reason
        receipts[index] = original

    abstain("publication_before_commit", 0, "published", 1)
    abstain("duplicate_checkpoint", 5, "checkpoint_after", receipts[4].checkpoint_after)
    abstain("duplicate_request", 5, "request", receipts[4].request)
    abstain("reordered_boundary", 4, "boundary", 6)
    abstain("second_half_open_probe", 4, "half_open", 1)
    abstain("epoch_attempt_budget", 2, "attempts", 3, 3)
    q.capacity = 5
    capacity_code, capacity_c, _ = invoke()
    q.capacity = 8
    old_new = p.new_epoch
    p.new_epoch = p.old_epoch
    q.expected_policy = ident(lib, p)
    bad_c, bad_s = Cert(), Summary()
    C.memset(C.byref(bad_c), 0xA5, C.sizeof(bad_c))
    C.memset(C.byref(bad_s), 0x5A, C.sizeof(bad_s))
    before = bytes(bad_c), bytes(bad_s)
    same_epoch_code = lib.wm_audit_multi_failure_recovery_epoch(
        C.byref(q), C.byref(bad_c), C.byref(bad_s)
    )
    same_epoch_atomic = same_epoch_code != 0 and before == (bytes(bad_c), bytes(bad_s))
    p.new_epoch = old_new
    q.expected_policy = ident(lib, p)
    q.reserved0 = 1
    bad_c, bad_s = Cert(), Summary()
    before = bytes(bad_c), bytes(bad_s)
    reserved_code = lib.wm_audit_multi_failure_recovery_epoch(
        C.byref(q), C.byref(bad_c), C.byref(bad_s)
    )
    reserved_atomic = reserved_code != 0 and before == (bytes(bad_c), bytes(bad_s))
    q.reserved0 = 0
    gates = {
        "complete_epoch_transition": code == 0 and c.complete and c.circuit_closed,
        "six_boundaries_in_order": bool(c.schedule_complete and c.boundary_order),
        "commit_publish_and_reap": bool(c.commit_publish and c.terminate_reap),
        "budgets_and_single_probe": bool(
            c.epoch_budget and c.lifetime_budget and c.one_probe
        ),
        "strict_epoch_and_authenticated_reset": bool(
            c.strict_epoch and c.reset_authenticated
        ),
        "cross_epoch_nonreuse": bool(c.no_checkpoint_reuse and c.no_request_reuse),
        "no_duplicate_or_skip": bool(
            c.no_duplicate_commit and c.no_duplicate_publish and c.no_skipped
        ),
        "capacity_abstention": capacity_code == 0
        and capacity_c.abstained
        and capacity_c.reason == 2,
        "same_epoch_and_reserved_atomic": same_epoch_atomic and reserved_atomic,
        "adversarial_controls": all(controls.values()),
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
        "phase": "structural-construction",
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "controls": controls,
        "old_epoch": c.old_epoch,
        "new_epoch": c.new_epoch,
        "lifetime_attempts": c.lifetime_attempts,
        "lifetime_replays": c.lifetime_replays,
        "claim_boundary": "Authenticated finite epoch-history verification; process-level multi-boundary injection remains pending.",
        "project_complete": False,
    }
    (R / "data/round-528-recovery-epoch-structural-construction.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
