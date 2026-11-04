"""Focused construction verifier for ABI191 supervised restart recovery."""

import ctypes as C, hashlib, importlib.util, json, os, pathlib, sys

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round527/Release/worldmodel_action_filter.dll"
ROOT = R / "build-round527/Release"
NORMAL = ROOT / "worldmodel_test_provider_worker.exe"
FAILURE = ROOT / "worldmodel_test_provider_worker_crash_step1.exe"
RESTORE_FAILURE = ROOT / "worldmodel_test_provider_worker_restore_fail.exe"
DUPLICATE = ROOT / "worldmodel_test_provider_worker_duplicate.exe"
REORDER = ROOT / "worldmodel_test_provider_worker_reorder.exe"


def load(n, f):
    spec = importlib.util.spec_from_file_location(n, R / "experiments" / f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


m526 = load("r526_for_527", "526_out_of_process_provider_containment_harness.py")
m525 = m526.m525


class Checkpoint(C.Structure):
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


class Policy(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "abi",
            "proposal",
            "revision",
            "available",
            "max_attempts",
            "max_replays",
            "checkpoint_each",
            "publish_after_commit",
            "terminate_before_restart",
            "reap_before_restart",
            "circuit",
            "new_epoch",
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
            "process_certificate",
            "process_summary",
            "bundle",
            "failure_manifest",
            "recovery_manifest",
            "checkpoint_schema",
            "supervisor",
            "toolchain",
            "clock",
            "os_policy",
            "initial_epoch",
            "base_backoff",
            "max_backoff",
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
                "event_capacity",
                "checkpoint_capacity",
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
                "expected_process_certificate",
                "expected_process_summary",
                "expected_process_request",
                "expected_policy",
                "expected_failure_manifest",
                "expected_recovery_manifest",
                "expected_initial_checkpoint",
                "expected_bundle",
                "expected_checkpoint_schema",
                "expected_supervisor",
                "expected_toolchain",
                "expected_clock",
                "expected_os_policy",
            )
        ]
        + [
            ("process_certificate", C.POINTER(m526.Cert)),
            ("process_summary", C.POINTER(m526.Summary)),
            ("process_request", C.POINTER(m526.Req)),
            ("policy", C.POINTER(Policy)),
            ("failure_manifest", C.POINTER(m526.Manifest)),
            ("recovery_manifest", C.POINTER(m526.Manifest)),
            ("initial_checkpoint", C.POINTER(Checkpoint)),
        ]
    )


class Event(C.Structure):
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


U32 = (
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
U64 = (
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


class Cert(C.Structure):
    _fields_ = (
        [(n, C.c_uint32) for n in U32]
        + [(n, C.c_uint64) for n in U64]
        + [("terminal_checkpoint", Checkpoint), ("events", Event * 16)]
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
    "target",
    "events",
    "attempts",
    "replays",
    "checkpoint_count",
    "published_count",
    "predecessor",
    "policy_valid",
    "checkpoint_chain",
    "restore",
    "idempotency",
    "no_duplicate_commit",
    "no_duplicate_publish",
    "no_skipped",
    "recovered",
    "equivalent",
    "circuit",
    "deadline",
    "worker_closed",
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
)


class Summary(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in SU32] + [
        (n, C.c_uint64)
        for n in (
            "evaluation_id",
            "process_evaluation",
            "policy_id",
            "epoch",
            "terminal_checkpoint",
            "elapsed_ms",
        )
    ]


def ident(lib, v):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(v), C.POINTER(C.c_ubyte)), C.sizeof(v)
    )


def launch_manifest(lib, lc, ls, lr, worker, binary):
    raw = worker.read_bytes()
    m = m526.Manifest()
    m.size = C.sizeof(m)
    m.abi = 190
    m.proposal = 1
    m.revision = 1
    m.available = 1
    m.immutable = 1
    m.platform = 1
    m.major = 1
    m.endpoints = 2
    m.inherit_only = 1
    m.environment_disabled = 1
    m.search_disabled = 1
    m.working_disabled = 1
    m.children_disabled = 1
    m.breakaway_disabled = 1
    m.kill_requested = 1
    m.memory_requested = 1
    m.process_requested = 1
    m.ui_requested = 1
    m.evidence = 52701
    m.manifest_id = binary + 10
    m.provenance = 52702
    m.seal = 52703
    m.loader_certificate = ident(lib, lc)
    m.loader_summary = ident(lib, ls)
    m.provider_bundle = lr.expected_bundle
    m.worker_binary = binary
    m.protocol = 52704
    m.launcher = 52705
    m.toolchain = 52706
    m.os_policy = 52707
    m.resource_policy = 52708
    m.file_length = len(raw)
    m.timeout_ms = 1000
    m.memory_limit = 64 * 1024 * 1024
    m.message_limit = 376
    m.request_limit = 8
    m.sha256[:] = hashlib.sha256(raw).digest()
    m.root = str(ROOT.resolve()).encode()
    m.relative = worker.name.encode()
    return m


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    for fn in (
        "wm_plan_exact_binomial_acceptance_boundaries",
        "wm_join_presealed_acceptance_boundary_attainment",
        "wm_audit_presealed_multi_endpoint_acceptance_suite",
        "wm_audit_presealed_factorial_benchmark_coverage",
        "wm_audit_presealed_out_of_design_generalization_challenge",
        "wm_audit_presealed_novelty_stratified_replication",
        "wm_audit_presealed_novelty_source_lineage",
        "wm_audit_presealed_source_attestation_receipts",
        "wm_evaluate_authenticated_novelty_evidence_promotion",
        "wm_derive_authenticated_novelty_evidence_remediation",
        "wm_audit_authenticated_remediation_persistence_trajectory",
        "wm_audit_cross_cycle_evidence_nonreuse",
        "wm_evaluate_nonreuse_qualified_persistent_promotion",
        "wm_audit_cross_cycle_dependence_clusters",
        "wm_evaluate_cluster_qualified_persistent_promotion",
        "wm_derive_dependence_cluster_remediation_manifest",
        "wm_audit_dependence_cluster_remediation_closure",
        "wm_evaluate_remediation_closure_qualified_promotion",
        "wm_audit_cluster_closure_persistence_trajectory",
        "wm_audit_joint_evidence_cluster_persistence",
        "wm_verify_terminal_joint_persistence_lineage_renewal",
        "wm_evaluate_terminal_lineage_qualified_promotion",
        "wm_register_promoted_model_artifact",
        "wm_verify_embodiment_adapter_conformance",
        "wm_run_offline_portable_inference_session",
        "wm_verify_portable_model_provider_plugin_conformance",
        "wm_load_offline_shared_library_plugin",
        "wm_run_out_of_process_provider",
        "wm_supervise_provider_restart_recovery",
    ):
        getattr(lib, fn).restype = C.c_uint32
    prior = m525.build(lib, 1)
    assert prior[0] == 0 and prior[1].valid_positive
    lc, ls, lr = prior[1], prior[2], prior[4]
    normal = launch_manifest(lib, lc, ls, lr, NORMAL, 52720)
    nmi = ident(lib, normal)
    pq = m526.Req()
    pq.size = C.sizeof(pq)
    pq.abi = 190
    pq.proposal = 1
    pq.revision = 1
    pq.event_capacity = 8
    pq.message_capacity = 8
    pq.evidence = 52721
    pq.evaluation_id = 52722
    pq.provenance = 52723
    pq.expected_loader_certificate = normal.loader_certificate
    pq.expected_loader_summary = normal.loader_summary
    pq.expected_manifest = nmi
    pq.expected_bundle = normal.provider_bundle
    pq.expected_worker = normal.worker_binary
    pq.expected_protocol = normal.protocol
    pq.expected_launcher = normal.launcher
    pq.expected_toolchain = normal.toolchain
    pq.expected_os_policy = normal.os_policy
    pq.expected_resource_policy = normal.resource_policy
    pq.loader_certificate = C.pointer(lc)
    pq.loader_summary = C.pointer(ls)
    pq.loader_request = C.pointer(lr)
    pq.manifest = C.pointer(normal)
    pc, ps = m526.Cert(), m526.Summary()
    assert (
        lib.wm_run_out_of_process_provider(C.byref(pq), C.byref(pc), C.byref(ps)) == 0
        and pc.transcript
    )
    failure = launch_manifest(lib, lc, ls, lr, FAILURE, 52730)
    recovery = launch_manifest(lib, lc, ls, lr, NORMAL, 52731)
    fi, ri = ident(lib, failure), ident(lib, recovery)
    policy = Policy()
    policy.size = C.sizeof(policy)
    policy.abi = 191
    policy.proposal = 1
    policy.revision = 1
    policy.available = 1
    policy.max_attempts = 2
    policy.max_replays = 1
    policy.checkpoint_each = 1
    policy.publish_after_commit = 1
    policy.terminate_before_restart = 1
    policy.reap_before_restart = 1
    policy.circuit = 1
    policy.new_epoch = 1
    policy.evidence = 52740
    policy.policy_id = 52741
    policy.provenance = 52742
    policy.seal = 52743
    policy.process_certificate = ident(lib, pc)
    policy.process_summary = ident(lib, ps)
    policy.bundle = normal.provider_bundle
    policy.failure_manifest = fi
    policy.recovery_manifest = ri
    policy.checkpoint_schema = 52744
    policy.supervisor = 52745
    policy.toolchain = 52746
    policy.clock = 52747
    policy.os_policy = 52748
    policy.initial_epoch = 52749
    policy.base_backoff = 1
    policy.max_backoff = 4
    policy.deadline = 5000
    pi = ident(lib, policy)
    q = Req()
    q.size = C.sizeof(q)
    q.abi = 191
    q.proposal = 1
    q.revision = 1
    q.event_capacity = 16
    q.checkpoint_capacity = 256
    q.evidence = 52750
    q.evaluation_id = 52751
    q.provenance = 52752
    q.expected_process_certificate = policy.process_certificate
    q.expected_process_summary = policy.process_summary
    q.expected_process_request = ident(lib, pq)
    q.expected_policy = pi
    q.expected_failure_manifest = fi
    q.expected_recovery_manifest = ri
    q.expected_bundle = policy.bundle
    q.expected_checkpoint_schema = policy.checkpoint_schema
    q.expected_supervisor = policy.supervisor
    q.expected_toolchain = policy.toolchain
    q.expected_clock = policy.clock
    q.expected_os_policy = policy.os_policy
    q.process_certificate = C.pointer(pc)
    q.process_summary = C.pointer(ps)
    q.process_request = C.pointer(pq)
    q.policy = C.pointer(policy)
    q.failure_manifest = C.pointer(failure)
    q.recovery_manifest = C.pointer(recovery)
    c, s = Cert(), Summary()
    code = lib.wm_supervise_provider_restart_recovery(
        C.byref(q), C.byref(c), C.byref(s)
    )

    # A second execution must produce the same semantic receipt stream.  Wall-clock
    # duration is deliberately excluded from this deterministic comparison.
    repeat_c, repeat_s = Cert(), Summary()
    repeat_code = lib.wm_supervise_provider_restart_recovery(
        C.byref(q), C.byref(repeat_c), C.byref(repeat_s)
    )
    receipt_bytes = C.sizeof(Event) * c.event_count
    deterministic_receipts = (
        repeat_code == 0
        and repeat_c.complete
        and repeat_c.event_count == c.event_count
        and C.string_at(C.addressof(repeat_c.events), receipt_bytes)
        == C.string_at(C.addressof(c.events), receipt_bytes)
    )

    # Every malformed or cross-context checkpoint is rejected before any caller
    # output byte is changed.  This is an API atomicity property, not a claim that
    # arbitrary external checkpoint state is semantically trustworthy.
    checkpoint = Checkpoint()
    checkpoint.size = C.sizeof(checkpoint)
    checkpoint.abi = 191
    checkpoint.proposal = 1
    checkpoint.revision = 1
    checkpoint.state_bytes = 64
    checkpoint.completed_step = 1
    checkpoint.committed = 1
    checkpoint.immutable = 1
    checkpoint.checkpoint_id = 52760
    checkpoint.session = policy.initial_epoch
    checkpoint.epoch = policy.initial_epoch
    checkpoint.bundle = policy.bundle
    checkpoint.worker = failure.worker_binary
    checkpoint.logical_request = c.first_request
    checkpoint.seal = policy.seal
    checkpoint.state[0] = 1
    checkpoint.state[1] = 1
    state = bytes(checkpoint.state[: checkpoint.state_bytes])
    checkpoint.sha[:] = hashlib.sha256(state).digest()
    checkpoint.state_identity = lib.wm_certificate_content_id(
        C.cast(checkpoint.state, C.POINTER(C.c_ubyte)), checkpoint.state_bytes
    )

    def rejected_atomically(mutator):
        candidate = Checkpoint.from_buffer_copy(bytes(checkpoint))
        mutator(candidate)
        q.initial_checkpoint = C.pointer(candidate)
        q.expected_initial_checkpoint = ident(lib, candidate)
        out, summary = Cert(), Summary()
        C.memset(C.byref(out), 0xA5, C.sizeof(out))
        C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
        before = bytes(out), bytes(summary)
        result = lib.wm_supervise_provider_restart_recovery(
            C.byref(q), C.byref(out), C.byref(summary)
        )
        return result != 0 and before == (bytes(out), bytes(summary))

    checkpoint_controls = {
        "corrupt_digest": rejected_atomically(
            lambda z: z.sha.__setitem__(0, z.sha[0] ^ 0xFF)
        ),
        "stale_step": rejected_atomically(lambda z: setattr(z, "completed_step", 0)),
        "future_step": rejected_atomically(lambda z: setattr(z, "completed_step", 2)),
        "cross_session": rejected_atomically(lambda z: setattr(z, "epoch", z.epoch + 1)),
        "cross_provider": rejected_atomically(lambda z: setattr(z, "bundle", z.bundle + 1)),
    }
    q.initial_checkpoint = C.POINTER(Checkpoint)()
    q.expected_initial_checkpoint = 0

    def invoke():
        out, summary = Cert(), Summary()
        result = lib.wm_supervise_provider_restart_recovery(
            C.byref(q), C.byref(out), C.byref(summary)
        )
        return result, out, summary

    q.event_capacity = 15
    capacity_code, capacity_c, _ = invoke()
    q.event_capacity = 16

    original_available = policy.available
    policy.available = 0
    q.expected_policy = ident(lib, policy)
    unavailable_code, unavailable_c, _ = invoke()
    policy.available = original_available

    original_deadline = policy.deadline
    policy.deadline = failure.timeout_ms
    q.expected_policy = ident(lib, policy)
    deadline_code, deadline_c, _ = invoke()
    policy.deadline = original_deadline

    restore_failure = launch_manifest(lib, lc, ls, lr, RESTORE_FAILURE, 52732)
    original_recovery = q.recovery_manifest
    original_recovery_identity = policy.recovery_manifest
    policy.recovery_manifest = ident(lib, restore_failure)
    q.recovery_manifest = C.pointer(restore_failure)
    q.expected_recovery_manifest = policy.recovery_manifest
    q.expected_policy = ident(lib, policy)
    restore_code, restore_c, _ = invoke()

    protocol_controls = {}
    for label, worker, binary in (
        ("duplicate_acknowledgement", DUPLICATE, 52733),
        ("reordered_receipt", REORDER, 52734),
    ):
        adversarial = launch_manifest(lib, lc, ls, lr, worker, binary)
        policy.recovery_manifest = ident(lib, adversarial)
        q.recovery_manifest = C.pointer(adversarial)
        q.expected_recovery_manifest = policy.recovery_manifest
        q.expected_policy = ident(lib, policy)
        adversarial_code, adversarial_c, _ = invoke()
        protocol_controls[label] = (
            adversarial_code == 0
            and adversarial_c.abstained
            and adversarial_c.reason == 4
            and adversarial_c.circuit_open
            and adversarial_c.published_count <= 2
            and adversarial_c.no_duplicate_commit
            and adversarial_c.no_duplicate_publish
            and adversarial_c.worker_closed
            and adversarial_c.host_survived
        )

    q.recovery_manifest = original_recovery
    policy.recovery_manifest = original_recovery_identity
    q.expected_recovery_manifest = original_recovery_identity
    q.expected_policy = ident(lib, policy)

    q.reserved0 = 1
    reserved_out, reserved_summary = Cert(), Summary()
    C.memset(C.byref(reserved_out), 0xA5, C.sizeof(reserved_out))
    C.memset(C.byref(reserved_summary), 0x5A, C.sizeof(reserved_summary))
    reserved_before = bytes(reserved_out), bytes(reserved_summary)
    reserved_code = lib.wm_supervise_provider_restart_recovery(
        C.byref(q), C.byref(reserved_out), C.byref(reserved_summary)
    )
    reserved_atomic = reserved_code != 0 and reserved_before == (
        bytes(reserved_out),
        bytes(reserved_summary),
    )
    q.reserved0 = 0

    alias_buffer = Cert()
    alias_before = bytes(alias_buffer)
    alias_code = lib.wm_supervise_provider_restart_recovery(
        C.byref(q),
        C.byref(alias_buffer),
        C.cast(C.byref(alias_buffer), C.POINTER(Summary)),
    )
    alias_atomic = alias_code != 0 and bytes(alias_buffer) == alias_before
    gates = {
        "complete_recovery": code == 0 and c.complete and c.equivalent,
        "exact_attempt_and_replay_bounds": c.attempts == 2 and c.replays == 1,
        "two_commits_two_publishes": c.checkpoint_count == 2 and c.published_count == 2,
        "termination_reap_restore_order": bool(
            c.terminate_order and c.reap_order and c.restore
        ),
        "checkpoint_chain": bool(
            c.checkpoint_chain
            and c.terminal_checkpoint.previous == c.initial_checkpoint_identity
        ),
        "no_duplicate_or_skip": bool(
            c.no_duplicate_commit and c.no_duplicate_publish and c.no_skipped
        ),
        "deadline_and_cleanup": bool(
            c.deadline and c.worker_closed and c.host_survived
        ),
        "sixteen_receipts": c.event_count == 16,
        "deterministic_semantic_receipts": deterministic_receipts,
        "checkpoint_rejections_are_atomic": all(checkpoint_controls.values()),
        "capacity_abstains_without_launch": capacity_code == 0
        and capacity_c.abstained
        and capacity_c.reason == 2
        and capacity_c.attempts == 0,
        "unavailable_abstains_without_launch": unavailable_code == 0
        and unavailable_c.abstained
        and unavailable_c.reason == 1
        and unavailable_c.attempts == 0,
        "deadline_abstains_after_safe_recovery": deadline_code == 0
        and deadline_c.abstained
        and deadline_c.reason == 3
        and deadline_c.equivalent
        and not deadline_c.deadline,
        "restore_failure_opens_circuit": restore_code == 0
        and restore_c.abstained
        and restore_c.reason == 4
        and restore_c.circuit_open
        and restore_c.published_count == 1
        and restore_c.worker_closed
        and restore_c.host_survived,
        "duplicate_and_reordered_protocol_fail_closed": all(protocol_controls.values()),
        "reserved_and_alias_rejections_are_atomic": reserved_atomic and alias_atomic,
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
        "round": 527,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "attempts": c.attempts,
        "replays": c.replays,
        "checkpoints": c.checkpoint_count,
        "published": c.published_count,
        "events": c.event_count,
        "receipt_diagnostics": [
            {
                "event": c.events[i].event,
                "attempt": c.events[i].attempt,
                "step": c.events[i].step,
                "succeeded": bool(c.events[i].succeeded),
                "published": bool(c.events[i].published),
            }
            for i in range(c.event_count)
        ],
        "flags": {
            "checkpoint_export": bool(c.checkpoint_export),
            "restore": bool(c.restore),
            "recovered": bool(c.recovered),
            "equivalent": bool(c.equivalent),
        },
        "initial_checkpoint": c.initial_checkpoint_identity,
        "terminal_checkpoint": c.terminal_checkpoint_identity,
        "elapsed_ms": c.elapsed_ms,
        "negative_controls": {
            "checkpoint": checkpoint_controls,
            "capacity_reason": capacity_c.reason,
            "unavailable_reason": unavailable_c.reason,
            "deadline_reason": deadline_c.reason,
            "restore_failure_reason": restore_c.reason,
            "restore_failure_circuit_open": bool(restore_c.circuit_open),
            "protocol": protocol_controls,
            "reserved_atomic": reserved_atomic,
            "alias_atomic": alias_atomic,
        },
        "project_complete": False,
    }
    (R / "data/round-527-supervised-provider-restart-recovery.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, indent=2))
    sys.stdout.flush()
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    os._exit(main())
