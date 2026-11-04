"""Focused ABI193 company-provider capability routing verifier."""

import ctypes as C, importlib.util, json, pathlib, sys

R = pathlib.Path(__file__).resolve().parents[1]
DLL = R / "build-round529/Release/worldmodel_action_filter.dll"


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, R / "experiments" / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


e = load("r528_for_529", "528_multi_failure_recovery_epoch_harness.py")
w = load("r528_worker_for_529", "528_worker_failure_boundary_harness.py")


class Provider(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "abi",
            "proposal",
            "revision",
            "available",
            "quarantined",
            "circuit",
            "stale",
            "target",
            "state_dim",
            "action_dim",
            "memory_dim",
            "numerical",
            "action_modes",
            "recovery_level",
            "reserved0",
        )
    ] + [
        (n, C.c_uint64)
        for n in (
            "provider",
            "bundle",
            "descriptor",
            "adapter",
            "recovery",
            "capability",
            "latency",
            "epoch",
            "seal",
        )
    ]


class Task(C.Structure):
    _fields_ = [
        (n, C.c_uint32)
        for n in (
            "size",
            "abi",
            "proposal",
            "revision",
            "target",
            "state_dim",
            "action_dim",
            "memory_dim",
            "numerical",
            "action_modes",
            "min_recovery",
            "reserved0",
        )
    ] + [
        (n, C.c_uint64)
        for n in ("task_id", "schema", "max_latency", "min_epoch", "seal")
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
            "prefer_recovery",
            "prefer_latency",
            "stable_tie",
            "explain",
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
            "recovery_weight",
            "latency_weight",
            "router",
            "toolchain",
            "clock",
            "platform",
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
                "provider_count",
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
                "expected_epoch",
                "expected_catalog",
                "expected_task",
                "expected_policy",
                "expected_router",
                "expected_toolchain",
                "expected_clock",
                "expected_platform",
            )
        ]
        + [
            ("epoch", C.POINTER(e.Cert)),
            ("providers", C.POINTER(Provider)),
            ("task", C.POINTER(Task)),
            ("policy", C.POINTER(Policy)),
        ]
    )


class Decision(C.Structure):
    _fields_ = [
        (n, C.c_uint32) for n in ("rank", "eligible", "rejection", "selected")
    ] + [
        (n, C.c_uint64)
        for n in (
            "provider",
            "bundle",
            "descriptor",
            "adapter",
            "recovery",
            "score",
            "identity",
        )
    ]


CU32 = (
    "size",
    "abi",
    "accepted",
    "status",
    "complete",
    "abstained",
    "revision",
    "reason",
    "provider_count",
    "decision_count",
    "predecessor",
    "identity_consistent",
    "catalog_valid",
    "task_valid",
    "policy_valid",
    "hard_filter",
    "explained",
    "compatible_count",
    "selected_count",
    "stable_tie",
    "permutation",
    "binding",
    "no_weakening",
    "network",
    "device",
    "actuator",
    "controller",
    "hardware",
    "execution",
    "quality",
    "semantic_physics",
    "realtime",
    "safety",
    "deployment",
    "reserved0",
    "reserved1",
)
CU64 = (
    "evidence",
    "evaluation_id",
    "provenance",
    "epoch_identity",
    "catalog_identity",
    "task_identity",
    "policy_identity",
    "policy_id",
    "router",
    "toolchain",
    "clock",
    "platform",
    "selected_provider",
    "selected_bundle",
    "selected_descriptor",
    "selected_adapter",
    "selected_recovery",
    "selected_score",
    "seal",
)


class Cert(C.Structure):
    _fields_ = (
        [(n, C.c_uint32) for n in CU32]
        + [(n, C.c_uint64) for n in CU64]
        + [("decisions", Decision * 8)]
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
    "provider_count",
    "compatible_count",
    "selected_count",
    "hard_filter",
    "explained",
    "stable_tie",
    "permutation",
    "binding",
    "execution",
    "safety",
    "deployment",
)


class Summary(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in SU32] + [
        (n, C.c_uint64)
        for n in (
            "evaluation_id",
            "policy_id",
            "selected_provider",
            "selected_bundle",
            "selected_score",
        )
    ]


def ident(lib, v, n=None):
    return lib.wm_certificate_content_id(
        C.cast(C.byref(v), C.POINTER(C.c_ubyte)), n or C.sizeof(v)
    )


def provider(pid, target, recovery, latency, **flags):
    d = Provider()
    d.size = C.sizeof(d)
    d.abi = 193
    d.proposal = 1
    d.revision = 1
    d.available = flags.get("available", 1)
    d.quarantined = flags.get("quarantined", 0)
    d.circuit = flags.get("circuit", 0)
    d.stale = flags.get("stale", 0)
    d.target = target
    d.state_dim = 4
    d.action_dim = 4
    d.memory_dim = 2
    d.numerical = 1
    d.action_modes = 3
    d.recovery_level = recovery
    d.provider = pid
    d.bundle = pid + 1000
    d.descriptor = pid + 2000
    d.adapter = pid + 3000
    d.recovery = pid + 4000
    d.capability = pid + 5000
    d.latency = latency
    d.epoch = 52901
    d.seal = 52902
    return d


def main():
    lib = C.CDLL(str(DLL))
    lib.wm_certificate_content_id.restype = C.c_uint64
    lib.wm_route_provider_capabilities.restype = C.c_uint32
    w.ROOT = R / "build-round529/Release"
    epoch = e.Cert()
    epoch.size = C.sizeof(epoch)
    epoch.abi = 192
    epoch.accepted = 1
    epoch.status = 1
    epoch.complete = 1
    epoch.circuit_closed = 1
    epoch.host_survived = 1
    epoch.evaluation_id = 52903
    epoch_id = ident(lib, epoch)
    base = [
        provider(10, 2, 2, 600),
        provider(20, 1, 3, 800),
        provider(30, 1, 2, 100),
        provider(40, 3, 5, 50, quarantined=1),
    ]
    worker_bytes = (
        R / "build-round529/Release/worldmodel_test_provider_worker.exe"
    ).read_bytes()
    worker_buffer = (C.c_ubyte * len(worker_bytes)).from_buffer_copy(worker_bytes)
    selected_binary_identity = lib.wm_certificate_content_id(
        worker_buffer, len(worker_bytes)
    )
    base[1].bundle = selected_binary_identity
    t = Task()
    t.size = C.sizeof(t)
    t.abi = 193
    t.proposal = 1
    t.revision = 1
    t.target = 1
    t.state_dim = 4
    t.action_dim = 4
    t.memory_dim = 2
    t.numerical = 1
    t.action_modes = 1
    t.min_recovery = 2
    t.task_id = 52910
    t.schema = 52911
    t.max_latency = 1000
    t.min_epoch = 52900
    t.seal = 52912
    p = Policy()
    p.size = C.sizeof(p)
    p.abi = 193
    p.proposal = 1
    p.revision = 1
    p.available = 1
    p.prefer_recovery = 1
    p.prefer_latency = 1
    p.stable_tie = 1
    p.explain = 1
    p.evidence = 52920
    p.policy_id = 52921
    p.provenance = 52922
    p.seal = 52923
    p.recovery_weight = 1000
    p.latency_weight = 1
    p.router = 52924
    p.toolchain = 52925
    p.clock = 52926
    p.platform = 52927
    q = Req()
    q.size = C.sizeof(q)
    q.abi = 193
    q.proposal = 1
    q.revision = 1
    q.provider_count = 4
    q.capacity = 8
    q.evidence = 52930
    q.evaluation_id = 52931
    q.provenance = 52932
    q.expected_epoch = epoch_id
    q.expected_task = ident(lib, t)
    q.expected_policy = ident(lib, p)
    q.expected_router = p.router
    q.expected_toolchain = p.toolchain
    q.expected_clock = p.clock
    q.expected_platform = p.platform
    q.epoch = C.pointer(epoch)
    q.task = C.pointer(t)
    q.policy = C.pointer(p)

    def invoke(items):
        arr = (Provider * len(items))(*items)
        q.providers = C.cast(arr, C.POINTER(Provider))
        q.provider_count = len(items)
        q.expected_catalog = ident(lib, arr)
        c, s = Cert(), Summary()
        code = lib.wm_route_provider_capabilities(C.byref(q), C.byref(c), C.byref(s))
        return code, c, s, arr

    code, c, s, arr = invoke(base)
    rcode, rc, rs, rarr = invoke(list(reversed(base)))
    semantic = lambda x: [
        (
            x.decisions[i].provider,
            x.decisions[i].eligible,
            x.decisions[i].rejection,
            x.decisions[i].selected,
            x.decisions[i].score,
            x.decisions[i].identity,
        )
        for i in range(x.decision_count)
    ]
    robot_ok = bool(
        code == 0
        and c.complete
        and c.selected_provider == 20
        and c.compatible_count == 2
        and [c.decisions[i].provider for i in range(4)] == [10, 20, 30, 40]
        and c.decisions[0].rejection & 16
        and c.decisions[3].rejection & 2
    )
    permutation = (
        rcode == 0
        and rc.complete
        and rc.selected_provider == c.selected_provider
        and semantic(rc) == semantic(c)
    )
    t.target = 2
    q.expected_task = ident(lib, t)
    vcode, vc, vs, varr = invoke(base)
    virtual_ok = vcode == 0 and vc.complete and vc.selected_provider == 10
    t.target = 1
    q.expected_task = ident(lib, t)
    tie = [provider(50, 1, 2, 500), provider(45, 1, 2, 500)]
    tiecode, tiec, _, _ = invoke(tie)
    tie_ok = tiecode == 0 and tiec.complete and tiec.selected_provider == 45
    old_min = t.min_recovery
    t.min_recovery = 99
    q.expected_task = ident(lib, t)
    ncode, nc, _, _ = invoke(base)
    no_match = ncode == 0 and nc.abstained and nc.reason == 3 and nc.selected_count == 0
    t.min_recovery = old_min
    q.expected_task = ident(lib, t)
    rejected = [
        provider(101, 1, 2, 500, available=0),
        provider(102, 1, 2, 500, quarantined=1),
        provider(103, 1, 2, 500, circuit=1),
        provider(104, 1, 2, 500, stale=1),
        provider(105, 2, 2, 500),
        provider(106, 1, 2, 500),
        provider(107, 1, 2, 500),
        provider(108, 1, 1, 2000),
    ]
    rejected[5].state_dim = 5
    rejected[5].numerical = 2
    rejected[6].action_modes = 2
    rejected[7].epoch = 1
    xcode, xc, _, _ = invoke(rejected)
    rejection_union = 0
    for i in range(xc.decision_count):
        rejection_union |= xc.decisions[i].rejection
    exhaustive_rejections = (
        xcode == 0
        and xc.abstained
        and xc.reason == 3
        and rejection_union == 1023
        and all(xc.decisions[i].rejection for i in range(xc.decision_count))
    )
    q.capacity = 2
    capcode, capc, _, _ = invoke(base)
    capacity = capcode == 0 and capc.abstained and capc.reason == 2
    q.capacity = 8
    p.available = 0
    q.expected_policy = ident(lib, p)
    ucode, uc, _, _ = invoke(base)
    unavailable = ucode == 0 and uc.abstained and uc.reason == 1
    p.available = 1
    q.expected_policy = ident(lib, p)

    def atomic_bad(items, mutate_q=None):
        a = (Provider * len(items))(*items)
        q.providers = C.cast(a, C.POINTER(Provider))
        q.provider_count = len(items)
        q.expected_catalog = ident(lib, a)
        out, summary = Cert(), Summary()
        C.memset(C.byref(out), 0xA5, C.sizeof(out))
        C.memset(C.byref(summary), 0x5A, C.sizeof(summary))
        before = bytes(out), bytes(summary)
        if mutate_q:
            mutate_q()
        result = lib.wm_route_provider_capabilities(
            C.byref(q), C.byref(out), C.byref(summary)
        )
        return result != 0 and before == (bytes(out), bytes(summary))

    dup = list(base)
    dup[1] = Provider.from_buffer_copy(bytes(dup[1]))
    dup[1].provider = dup[0].provider
    duplicate = atomic_bad(dup)
    malformed = list(base)
    malformed[0] = Provider.from_buffer_copy(bytes(malformed[0]))
    malformed[0].reserved0 = 1
    reserved_provider = atomic_bad(malformed)
    q.providers = C.cast(arr, C.POINTER(Provider))
    q.provider_count = 4
    q.expected_catalog = ident(lib, arr)
    old_expected = q.expected_task
    q.expected_task += 1
    cross_task = atomic_bad(base)
    q.expected_task = old_expected
    q.reserved0 = 1
    reserved_request = atomic_bad(base)
    q.reserved0 = 0
    alias_buf = C.create_string_buffer(max(C.sizeof(Cert), C.sizeof(Summary)))
    before = bytes(alias_buf)
    q.providers = C.cast(arr, C.POINTER(Provider))
    q.provider_count = 4
    q.expected_catalog = ident(lib, arr)
    alias = lib.wm_route_provider_capabilities(
        C.byref(q),
        C.cast(alias_buf, C.POINTER(Cert)),
        C.cast(alias_buf, C.POINTER(Summary)),
    )
    alias_atomic = alias == 7 and bytes(alias_buf) == before
    repeat_code, repeat_c, _, _ = invoke(base)
    deterministic = repeat_code == 0 and bytes(c) == bytes(repeat_c)
    selected_process = w.start("worldmodel_test_provider_worker.exe")
    w.hello(selected_process)
    w.exchange(selected_process, w.message(3, 2, bytes(w.input_for(0))), 4)
    _, selected_checkpoint_raw = w.exchange(selected_process, w.message(7, 4), 8)
    selected_checkpoint = w.Wire.from_buffer_copy(selected_checkpoint_raw)
    selected_process_smoke = (
        c.selected_bundle == selected_binary_identity
        and selected_checkpoint.completed_step == 1
        and w.clean(selected_process, 6)
    )
    gates = {
        "robot_hard_filter_then_score": robot_ok,
        "virtual_target_route": virtual_ok,
        "catalog_permutation_invariant": permutation,
        "stable_identity_tie_break": tie_ok,
        "no_compatible_abstains_without_weakening": no_match,
        "all_ten_hard_rejection_reasons_explained": exhaustive_rejections,
        "capacity_and_unavailable_distinct": capacity and unavailable,
        "duplicate_provider_and_malformed_capability_atomic": duplicate
        and reserved_provider,
        "cross_task_reserved_and_alias_atomic": cross_task
        and reserved_request
        and alias_atomic,
        "selected_binding_complete": bool(
            c.binding
            and c.selected_bundle
            and c.selected_descriptor
            and c.selected_adapter
            and c.selected_recovery
        ),
        "selected_content_addressed_provider_process_smoke": selected_process_smoke,
        "deterministic_certificate": deterministic,
        "no_quality_safety_transport_or_execution_claim": not any(
            (
                c.network,
                c.device,
                c.actuator,
                c.controller,
                c.hardware,
                c.execution,
                c.quality,
                c.semantic_physics,
                c.realtime,
                c.safety,
                c.deployment,
            )
        ),
    }
    report = {
        "round": 529,
        "result": "PASS" if all(gates.values()) else "FAIL",
        "gates": gates,
        "robot": {
            "selected_provider": c.selected_provider,
            "compatible": c.compatible_count,
            "score": c.selected_score,
            "decisions": [
                {
                    "provider": c.decisions[i].provider,
                    "eligible": bool(c.decisions[i].eligible),
                    "rejection_mask": c.decisions[i].rejection,
                    "selected": bool(c.decisions[i].selected),
                    "score": c.decisions[i].score,
                }
                for i in range(c.decision_count)
            ],
        },
        "virtual_selected_provider": vc.selected_provider,
        "tie_selected_provider": tiec.selected_provider,
        "claim_boundary": "Finite deterministic compatibility routing only; no provider quality, physical correctness, production availability, safety, deployment, or execution authority.",
        "project_complete": False,
    }
    (R / "data/round-529-provider-capability-routing.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
