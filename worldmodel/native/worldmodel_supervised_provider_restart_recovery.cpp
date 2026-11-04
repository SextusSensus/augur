#include "worldmodel_supervised_provider_restart_recovery.h"
#include <array>
#include <chrono>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#endif
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
constexpr uint64_t LEAD = UINT64_C(0x190526A55AA55A01),
                   TRAIL = UINT64_C(0x1905265AA55AA502);
thread_local wm_provider_recovery_certificate scratch;
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
template <size_t N> bool fixed(const char (&a)[N], std::string &s) {
  const void *z = std::memchr(a, 0, N);
  if (!z)
    return false;
  s.assign(a, static_cast<const char *>(z) - a);
  return !s.empty();
}
#if defined(_WIN32)
bool contained(const std::filesystem::path &r, const std::filesystem::path &t) {
  auto a = r.begin(), b = t.begin();
  for (; a != r.end(); ++a, ++b)
    if (b == t.end() || *a != *b)
      return false;
  return true;
}
bool file_bytes(const std::filesystem::path &p, std::vector<unsigned char> &v) {
  std::ifstream f(p, std::ios::binary);
  if (!f)
    return false;
  f.seekg(0, std::ios::end);
  auto n = f.tellg();
  if (n < 0)
    return false;
  v.resize(static_cast<size_t>(n));
  f.seekg(0);
  return v.empty() ||
         static_cast<bool>(f.read(reinterpret_cast<char *>(v.data()), n));
}
bool sha(const unsigned char *p, size_t n, unsigned char out[32]) {
  BCRYPT_ALG_HANDLE a = nullptr;
  BCRYPT_HASH_HANDLE h = nullptr;
  DWORD os = 0, got = 0;
  std::vector<unsigned char> obj;
  bool ok =
      BCryptOpenAlgorithmProvider(&a, BCRYPT_SHA256_ALGORITHM, nullptr, 0) >=
          0 &&
      BCryptGetProperty(a, BCRYPT_OBJECT_LENGTH, reinterpret_cast<PUCHAR>(&os),
                        sizeof(os), &got, 0) >= 0;
  if (ok) {
    obj.resize(os);
    ok = BCryptCreateHash(a, &h, obj.data(), os, nullptr, 0, 0) >= 0 &&
         BCryptHashData(h, const_cast<PUCHAR>(p), static_cast<ULONG>(n), 0) >=
             0 &&
         BCryptFinishHash(h, out, 32, 0) >= 0;
  }
  if (h)
    BCryptDestroyHash(h);
  if (a)
    BCryptCloseAlgorithmProvider(a, 0);
  return ok;
}
void closeh(HANDLE &h) {
  if (h && h != INVALID_HANDLE_VALUE)
    CloseHandle(h);
  h = nullptr;
}
struct Worker {
  HANDLE input = nullptr, output = nullptr, process = nullptr, thread = nullptr,
         job = nullptr;
  LPPROC_THREAD_ATTRIBUTE_LIST attributes = nullptr;
  std::vector<unsigned char> attribute_bytes;
  uint64_t timeout = 0;
  bool launched = false, reaped = false;
  bool start(const wm_presealed_provider_process_launch_manifest &m) {
    std::string rs, ps;
    if (!fixed(m.canonical_bundle_root, rs) ||
        !fixed(m.relative_worker_path, ps))
      return false;
    std::filesystem::path root = rs, rel = ps;
    if (rel.is_absolute())
      return false;
    for (const auto &part : rel)
      if (part == ".." || part == ".")
        return false;
    std::error_code ec;
    auto canon = std::filesystem::weakly_canonical(root, ec),
         target = std::filesystem::weakly_canonical(canon / rel, ec);
    if (ec || canon != root.lexically_normal() || !contained(canon, target))
      return false;
    std::vector<unsigned char> raw;
    if (!file_bytes(target, raw) || raw.size() != m.worker_file_length)
      return false;
    unsigned char digest[32]{};
    if (!sha(raw.data(), raw.size(), digest) ||
        std::memcmp(digest, m.worker_sha256, 32))
      return false;
    SECURITY_ATTRIBUTES sa{sizeof(sa), nullptr, TRUE};
    HANDLE child_in = nullptr, child_out = nullptr;
    if (!CreatePipe(&child_in, &input, &sa, 0) ||
        !CreatePipe(&output, &child_out, &sa, 0)) {
      closeh(child_in);
      closeh(child_out);
      stop();
      return false;
    }
    SetHandleInformation(input, HANDLE_FLAG_INHERIT, 0);
    SetHandleInformation(output, HANDLE_FLAG_INHERIT, 0);
    SIZE_T n = 0;
    InitializeProcThreadAttributeList(nullptr, 1, 0, &n);
    attribute_bytes.resize(n);
    attributes =
        reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(attribute_bytes.data());
    HANDLE inherited[2] = {child_in, child_out};
    STARTUPINFOEXA si{};
    si.StartupInfo.cb = sizeof(si);
    si.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
    si.StartupInfo.hStdInput = child_in;
    si.StartupInfo.hStdOutput = child_out;
    si.StartupInfo.hStdError = child_out;
    if (!InitializeProcThreadAttributeList(attributes, 1, 0, &n) ||
        !UpdateProcThreadAttribute(attributes, 0,
                                   PROC_THREAD_ATTRIBUTE_HANDLE_LIST, inherited,
                                   sizeof(inherited), nullptr, nullptr)) {
      closeh(child_in);
      closeh(child_out);
      stop();
      return false;
    }
    si.lpAttributeList = attributes;
    job = CreateJobObjectA(nullptr, nullptr);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};
    lim.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
                                           JOB_OBJECT_LIMIT_ACTIVE_PROCESS |
                                           JOB_OBJECT_LIMIT_PROCESS_MEMORY;
    lim.BasicLimitInformation.ActiveProcessLimit = 1;
    lim.ProcessMemoryLimit = static_cast<SIZE_T>(m.process_memory_limit_bytes);
    if (!job || !SetInformationJobObject(job, JobObjectExtendedLimitInformation,
                                         &lim, sizeof(lim))) {
      closeh(child_in);
      closeh(child_out);
      stop();
      return false;
    }
    std::string command = "\"" + target.string() + "\"";
    std::vector<char> cmd(command.begin(), command.end());
    cmd.push_back(0);
    char env[2] = {0, 0};
    PROCESS_INFORMATION pi{};
    bool made =
        CreateProcessA(
            target.string().c_str(), cmd.data(), nullptr, nullptr, TRUE,
            EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW | CREATE_SUSPENDED,
            env, canon.string().c_str(), &si.StartupInfo, &pi) != 0;
    closeh(child_in);
    closeh(child_out);
    if (!made) {
      stop();
      return false;
    }
    process = pi.hProcess;
    thread = pi.hThread;
    if (!AssignProcessToJobObject(job, process) ||
        ResumeThread(thread) == DWORD(-1)) {
      stop();
      return false;
    }
    timeout = m.wall_clock_timeout_ms;
    launched = true;
    return true;
  }
  bool write(const wm_provider_process_message &q) {
    DWORD n = 0;
    return WriteFile(input, &q, sizeof(q), &n, nullptr) && n == sizeof(q);
  }
  bool read(wm_provider_process_message &z) {
    auto start = std::chrono::steady_clock::now();
    for (;;) {
      DWORD available = 0;
      if (!PeekNamedPipe(output, nullptr, 0, nullptr, &available, nullptr))
        return false;
      if (available >= sizeof(z)) {
        DWORD n = 0;
        return ReadFile(output, &z, sizeof(z), &n, nullptr) && n == sizeof(z);
      }
      if (static_cast<uint64_t>(
              std::chrono::duration_cast<std::chrono::milliseconds>(
                  std::chrono::steady_clock::now() - start)
                  .count()) >= timeout)
        return false;
      Sleep(1);
    }
  }
  bool stop() {
    closeh(input);
    if (process) {
      DWORD w = WaitForSingleObject(process, 25);
      if (w == WAIT_TIMEOUT) {
        if (job)
          TerminateJobObject(job, 124);
        w = WaitForSingleObject(process, 5000);
      }
      reaped = w == WAIT_OBJECT_0;
    }
    closeh(thread);
    closeh(process);
    closeh(output);
    closeh(job);
    if (attributes) {
      DeleteProcThreadAttributeList(attributes);
      attributes = nullptr;
    }
    return reaped;
  }
  ~Worker() { stop(); }
};
bool exchange(Worker &w, uint64_t session, uint64_t request, uint64_t sequence,
              uint32_t send_type, uint32_t receive_type, const void *payload,
              uint32_t length, wm_provider_process_message &z) {
  wm_provider_process_message q{};
  q.struct_size = sizeof(q);
  q.abi_version = 190;
  q.protocol_major = 1;
  q.message_type = send_type;
  q.session_id = session;
  q.request_id = request;
  q.sequence = sequence;
  q.payload_length = length;
  q.leading_canary = LEAD;
  q.trailing_canary = TRAIL;
  if (length) {
    if (length > sizeof(q.payload))
      return false;
    std::memcpy(q.payload, payload, length);
    q.payload_identity = cid(payload, length);
    if (!sha(q.payload, length, q.payload_sha256))
      return false;
  }
  if (!w.write(q) || !w.read(z))
    return false;
  unsigned char digest[32]{};
  bool digest_ok =
      !z.payload_length || (z.payload_length <= sizeof(z.payload) &&
                            sha(z.payload, z.payload_length, digest) &&
                            !std::memcmp(digest, z.payload_sha256, 32));
  return z.struct_size == sizeof(z) && z.abi_version == 190 &&
         z.protocol_major == 1 && z.protocol_minor == 0 &&
         z.message_type == receive_type && z.session_id == session &&
         z.request_id == request && z.sequence == sequence + 1 &&
         z.payload_length <= sizeof(z.payload) && z.leading_canary == LEAD &&
         z.trailing_canary == TRAIL && digest_ok;
}
#endif
bool manifest_valid(const wm_presealed_provider_process_launch_manifest &m,
                    uint64_t identity) {
  return cid(&m, sizeof(m)) == identity && m.struct_size == sizeof(m) &&
         m.abi_version == 190 && m.proposal_only == 1 &&
         m.worker_available == 1 && m.immutable_during_session == 1 &&
         m.endpoint_count == 2 && m.inherit_only_declared_endpoints == 1 &&
         !m.network_handle_inheritance && !m.device_handle_inheritance &&
         !m.actuator_handle_inheritance && !m.controller_handle_inheritance &&
         !m.hardware_handle_inheritance &&
         m.kill_on_host_close_requested == 1 && m.memory_limit_requested == 1 &&
         m.active_process_limit_requested == 1;
}
#if defined(_WIN32)
void receipt(wm_provider_recovery_certificate &c, uint32_t type,
             uint32_t attempt, uint32_t step, bool ok, bool published,
             uint64_t checkpoint) {
  auto &e = c.events[c.event_count];
  e.sequence = c.event_count;
  e.event_type = type;
  e.attempt = attempt;
  e.logical_step = step;
  e.succeeded = ok;
  e.published = published;
  e.recovery_epoch = c.recovery_epoch;
  e.logical_request_identity = step ? c.second_logical_request_identity
                                    : c.first_logical_request_identity;
  e.checkpoint_identity = checkpoint;
  e.event_identity = cid(&e, sizeof(e) - sizeof(e.event_identity));
  ++c.event_count;
}
#endif
void fill(const wm_provider_recovery_certificate &c,
          wm_provider_recovery_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 191;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.target_class = c.target_class;
  s.event_count = c.event_count;
  s.attempt_count = c.attempt_count;
  s.replay_count = c.replay_count;
  s.committed_checkpoint_count = c.committed_checkpoint_count;
  s.published_output_count = c.published_output_count;
  s.predecessor_process_valid = c.predecessor_process_valid;
  s.policy_valid = c.policy_valid;
  s.checkpoint_chain_valid = c.checkpoint_chain_valid;
  s.restore_valid = c.restore_valid;
  s.idempotency_valid = c.idempotency_valid;
  s.no_duplicate_commit = c.no_duplicate_commit;
  s.no_duplicate_publish = c.no_duplicate_publish;
  s.no_skipped_step = c.no_skipped_step;
  s.recovered_transcript_reproduced = c.recovered_transcript_reproduced;
  s.recovery_equivalent = c.recovery_equivalent;
  s.circuit_open = c.circuit_open;
  s.total_deadline_respected = c.total_deadline_respected;
  s.worker_closed = c.worker_closed;
  s.host_survived = c.host_survived;
  s.evaluation_id = c.evaluation_id;
  s.process_evaluation_id = c.process_evaluation_id;
  s.recovery_policy_id = c.recovery_policy_id;
  s.recovery_epoch = c.recovery_epoch;
  s.terminal_checkpoint_identity = c.terminal_checkpoint_identity;
  s.elapsed_time_ms = c.elapsed_time_ms;
}
} // namespace
extern "C" uint32_t
wm_supervise_provider_restart_recovery(const wm_provider_recovery_request *r,
                                       wm_provider_recovery_certificate *out,
                                       wm_provider_recovery_summary *sum) {
  if (!r || !out || !sum || !r->process_certificate || !r->process_summary ||
      !r->process_request || !r->recovery_policy ||
      !r->failure_launch_manifest || !r->recovery_launch_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 191 ||
      r->proposal_only != 1 || !r->evaluation_revision || !r->event_capacity ||
      r->event_capacity > 16 || !r->checkpoint_capacity ||
      r->checkpoint_capacity > 256 || r->reserved0 || r->reserved1 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {r->expected_process_certificate_identity,
                               r->expected_process_summary_identity,
                               r->expected_process_request_identity,
                               r->expected_recovery_policy_identity,
                               r->expected_failure_launch_manifest_identity,
                               r->expected_recovery_launch_manifest_identity,
                               r->expected_provider_bundle_identity,
                               r->expected_checkpoint_schema_identity,
                               r->expected_supervisor_implementation_identity,
                               r->expected_supervisor_toolchain_identity,
                               r->expected_clock_identity,
                               r->expected_operating_system_policy_identity,
                               r->expected_initial_checkpoint_identity};
  for (size_t i = 0; i < 12; ++i)
    if (!expected[i])
      return INVALID;
  const void *inputs[] = {r,
                          r->process_certificate,
                          r->process_summary,
                          r->process_request,
                          r->recovery_policy,
                          r->failure_launch_manifest,
                          r->recovery_launch_manifest,
                          r->initial_checkpoint};
  const size_t sizes[] = {sizeof(*r),
                          sizeof(*r->process_certificate),
                          sizeof(*r->process_summary),
                          sizeof(*r->process_request),
                          sizeof(*r->recovery_policy),
                          sizeof(*r->failure_launch_manifest),
                          sizeof(*r->recovery_launch_manifest),
                          sizeof(wm_provider_state_checkpoint)};
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  for (size_t i = 0; i < 7 + (r->initial_checkpoint ? 1 : 0); ++i)
    if (overlap(out, sizeof(*out), inputs[i], sizes[i]) ||
        overlap(sum, sizeof(*sum), inputs[i], sizes[i]))
      return ALIAS;
  const auto &pc = *r->process_certificate;
  const auto &ps = *r->process_summary;
  const auto &pr = *r->process_request;
  const auto &p = *r->recovery_policy;
  const auto &fm = *r->failure_launch_manifest;
  const auto &rm = *r->recovery_launch_manifest;
  if (cid(&pc, sizeof(pc)) != expected[0] ||
      cid(&ps, sizeof(ps)) != expected[1] ||
      cid(&pr, sizeof(pr)) != expected[2] ||
      cid(&p, sizeof(p)) != expected[3] ||
      cid(&fm, sizeof(fm)) != expected[4] ||
      cid(&rm, sizeof(rm)) != expected[5])
    return INVALID;
  if (pc.struct_size != sizeof(pc) || pc.abi_version != 190 || !pc.complete ||
      !pc.transcript_reproduced || !pc.protocol_valid || !pc.worker_reaped ||
      !pc.host_survived || ps.struct_size != sizeof(ps) ||
      ps.abi_version != 190 || !ps.complete)
    return INVALID;
  if (!pr.loader_request || !pr.loader_request->plugin_descriptor ||
      !pr.loader_request->transcript_suite ||
      !manifest_valid(fm, expected[4]) || !manifest_valid(rm, expected[5]))
    return INVALID;
  const auto &d = *pr.loader_request->plugin_descriptor;
  const auto &q = *pr.loader_request->transcript_suite;
  if (q.step_count != 2 || d.required_state_bytes > 192 ||
      p.struct_size != sizeof(p) || p.abi_version != 191 ||
      p.proposal_only != 1 || !p.revision || p.recovery_available > 1 ||
      p.max_attempts < 2 || p.max_attempts > 4 ||
      p.max_uncommitted_replays != 1 || p.checkpoint_after_each_step != 1 ||
      p.publish_after_checkpoint_commit != 1 ||
      p.terminate_before_restart != 1 || p.reap_before_restart != 1 ||
      p.circuit_breaker_enabled != 1 || p.explicit_new_epoch_required != 1 ||
      p.network_access || p.device_access || p.actuator_access ||
      p.controller_access || p.hardware_access || p.execution_access ||
      p.reserved0 || p.reserved1 || p.reserved2 || !p.evidence_hash ||
      !p.policy_id || !p.provenance_hash || !p.sealing_identity ||
      p.process_certificate_identity != expected[0] ||
      p.process_summary_identity != expected[1] ||
      p.provider_bundle_identity != expected[6] ||
      p.failure_launch_manifest_identity != expected[4] ||
      p.recovery_launch_manifest_identity != expected[5] ||
      p.checkpoint_schema_identity != expected[7] ||
      p.supervisor_implementation_identity != expected[8] ||
      p.supervisor_toolchain_identity != expected[9] ||
      p.clock_identity != expected[10] ||
      p.operating_system_policy_identity != expected[11] ||
      !p.initial_recovery_epoch || !p.base_backoff_ms ||
      p.base_backoff_ms > p.max_backoff_ms ||
      p.total_deadline_ms < fm.wall_clock_timeout_ms)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 191;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.target_class = pc.target_class;
  c.predecessor_process_valid = 1;
  c.identity_consistent = 1;
  c.policy_valid = 1;
  c.checkpoint_schema_valid = 1;
  c.response_before_checkpoint_commit_denied = 1;
  c.terminate_before_restart_valid = 1;
  c.reap_before_restart_valid = 1;
  c.idempotency_valid = 1;
  c.replay_bound_valid = 1;
  c.step_order_valid = 1;
  c.no_duplicate_commit = 1;
  c.no_duplicate_publish = 1;
  c.no_skipped_step = 1;
  c.host_survived = 1;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.process_certificate_identity = expected[0];
  c.process_evaluation_id = pc.evaluation_id;
  c.recovery_policy_identity = expected[3];
  c.recovery_policy_id = p.policy_id;
  c.provider_bundle_identity = expected[6];
  c.checkpoint_schema_identity = expected[7];
  c.supervisor_implementation_identity = expected[8];
  c.supervisor_toolchain_identity = expected[9];
  c.clock_identity = expected[10];
  c.operating_system_policy_identity = expected[11];
  c.recovery_epoch = p.initial_recovery_epoch;
  c.first_logical_request_identity = cid(&q.steps[0], sizeof(q.steps[0]));
  c.second_logical_request_identity = cid(&q.steps[1], sizeof(q.steps[1]));
  c.sealing_identity = p.sealing_identity;
  if (r->initial_checkpoint) {
    const auto &i = *r->initial_checkpoint;
    if (!expected[12] || cid(&i, sizeof(i)) != expected[12] ||
        i.struct_size != sizeof(i) || i.abi_version != 191 ||
        i.proposal_only != 1 || !i.revision || !i.state_bytes ||
        i.state_bytes > d.required_state_bytes || i.completed_step != 1 ||
        i.committed != 1 || i.immutable_content_addressed != 1 || i.reserved0 ||
        i.reserved1 || i.reserved2 || i.reserved3 || !i.checkpoint_id ||
        i.recovery_epoch != p.initial_recovery_epoch ||
        i.provider_bundle_identity != expected[6] ||
        !i.worker_binary_identity || !i.logical_request_identity ||
        !i.state_identity || !i.sealing_identity)
      return INVALID;
#if defined(_WIN32)
    unsigned char checkpoint_digest[32]{};
    if (!sha(i.state, i.state_bytes, checkpoint_digest) ||
        std::memcmp(checkpoint_digest, i.state_sha256, 32) ||
        cid(i.state, i.state_bytes) != i.state_identity)
      return INVALID;
#else
    return INVALID;
#endif
  } else if (expected[12])
    return INVALID;
  if (r->event_capacity < 16 || r->checkpoint_capacity < d.required_state_bytes)
    c.abstention_reason = WM_PROVIDER_RECOVERY_ABSTAIN_CAPACITY;
  else if (!p.recovery_available)
    c.abstention_reason = WM_PROVIDER_RECOVERY_ABSTAIN_ARTIFACT_UNAVAILABLE;
  else {
#if defined(_WIN32)
    auto start = std::chrono::steady_clock::now();
    Worker first;
    bool launched = first.start(fm);
    c.attempt_count = launched ? 1 : 0;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_INITIAL_LAUNCH, 1, 0, launched, false,
            0);
    wm_provider_process_message z{};
    bool hello = launched && exchange(first, c.recovery_epoch, r->evaluation_id,
                                      0, 1, 2, &d, sizeof(d), z);
    wm_offline_inference_provider_input input0{};
    input0.struct_size = sizeof(input0);
    input0.state_dimension = q.state_dimension;
    input0.memory_dimension = q.memory_dimension;
    std::memcpy(input0.canonical_state, q.steps[0].expected_canonical_state,
                sizeof(input0.canonical_state));
    std::memcpy(input0.memory_in, q.steps[0].expected_memory_in,
                sizeof(input0.memory_in));
    bool sent0 = hello;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_REQUEST, 1, 0, sent0, false, 0);
    bool result0 = sent0 &&
                   exchange(first, c.recovery_epoch, r->evaluation_id, 2, 3, 4,
                            &input0, sizeof(input0), z) &&
                   z.payload_length == sizeof(wm_provider_process_infer_result);
    wm_provider_process_infer_result ir0{};
    if (result0)
      std::memcpy(&ir0, z.payload, sizeof(ir0));
    bool match0 =
        result0 &&
        !std::memcmp(ir0.output.canonical_action,
                     q.steps[0].expected_canonical_action,
                     sizeof(ir0.output.canonical_action)) &&
        !std::memcmp(ir0.output.memory_out, q.steps[0].expected_memory_out,
                     sizeof(ir0.output.memory_out));
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_RESPONSE_VALIDATED, 1, 0, match0,
            false, 0);
    wm_provider_process_message cz{};
    bool exported =
        match0 &&
        exchange(first, c.recovery_epoch, r->evaluation_id, 4, 7, 8, nullptr, 0,
                 cz) &&
        cz.payload_length == sizeof(wm_provider_checkpoint_wire_payload);
    wm_provider_checkpoint_wire_payload wire{};
    if (exported)
      std::memcpy(&wire, cz.payload, sizeof(wire));
    wm_provider_state_checkpoint checkpoint{};
    checkpoint.struct_size = sizeof(checkpoint);
    checkpoint.abi_version = 191;
    checkpoint.proposal_only = 1;
    checkpoint.revision = 1;
    checkpoint.state_bytes = wire.state_bytes;
    checkpoint.completed_step = wire.completed_step;
    checkpoint.committed = exported;
    checkpoint.immutable_content_addressed = 1;
    checkpoint.checkpoint_id = UINT64_C(527100);
    checkpoint.session_id = c.recovery_epoch;
    checkpoint.recovery_epoch = c.recovery_epoch;
    checkpoint.provider_bundle_identity = expected[6];
    checkpoint.worker_binary_identity = fm.worker_binary_identity;
    checkpoint.logical_request_identity = c.first_logical_request_identity;
    checkpoint.state_identity = cid(wire.state, wire.state_bytes);
    checkpoint.sealing_identity = p.sealing_identity;
    std::memcpy(checkpoint.state_sha256, wire.state_sha256, 32);
    std::memcpy(checkpoint.state, wire.state, wire.state_bytes);
    uint64_t checkpoint_id =
        exported ? cid(&checkpoint, sizeof(checkpoint)) : 0;
    c.initial_checkpoint_identity = checkpoint_id;
    c.checkpoint_export_valid = exported;
    c.committed_checkpoint_count = exported ? 1 : 0;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_CHECKPOINT_COMMITTED, 1, 0, exported,
            false, checkpoint_id);
    c.published_output_count = exported ? 1 : 0;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_OUTPUT_PUBLISHED, 1, 0, exported,
            exported, checkpoint_id);
    wm_offline_inference_provider_input input1{};
    input1.struct_size = sizeof(input1);
    input1.state_dimension = q.state_dimension;
    input1.memory_dimension = q.memory_dimension;
    input1.step_index = 1;
    std::memcpy(input1.canonical_state, q.steps[1].expected_canonical_state,
                sizeof(input1.canonical_state));
    std::memcpy(input1.memory_in, q.steps[1].expected_memory_in,
                sizeof(input1.memory_in));
    wm_provider_process_message failed{};
    bool unexpectedly_returned =
        exported && exchange(first, c.recovery_epoch, r->evaluation_id, 6, 3, 4,
                             &input1, sizeof(input1), failed);
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_FAILURE_OBSERVED, 1, 1,
            !unexpectedly_returned, false, checkpoint_id);
    bool reaped1 = first.stop();
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_TERMINATED, 1, 1, reaped1, false,
            checkpoint_id);
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_REAPED, 1, 1, reaped1, false,
            checkpoint_id);
    Sleep(static_cast<DWORD>(p.base_backoff_ms));
    c.backoff_schedule_valid = 1;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_BACKOFF, 1, 1, true, false,
            checkpoint_id);
    Worker recovery;
    bool restarted = reaped1 && recovery.start(rm);
    if (restarted)
      ++c.attempt_count;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_RESTARTED, 2, 1, restarted, false,
            checkpoint_id);
    wm_provider_process_message rz{};
    bool rhello =
        restarted && exchange(recovery, c.recovery_epoch, r->evaluation_id, 0,
                              1, 2, &d, sizeof(d), rz);
    bool restored =
        rhello && exchange(recovery, c.recovery_epoch, r->evaluation_id, 2, 9,
                           10, &wire, sizeof(wire), rz);
    c.restore_valid = restored;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_RESTORED, 2, 1, restored, false,
            checkpoint_id);
    bool replayed =
        restored &&
        exchange(recovery, c.recovery_epoch, r->evaluation_id, 4, 3, 4, &input1,
                 sizeof(input1), rz) &&
        rz.payload_length == sizeof(wm_provider_process_infer_result);
    wm_provider_process_infer_result ir1{};
    if (replayed)
      std::memcpy(&ir1, rz.payload, sizeof(ir1));
    bool match1 =
        replayed &&
        !std::memcmp(ir1.output.canonical_action,
                     q.steps[1].expected_canonical_action,
                     sizeof(ir1.output.canonical_action)) &&
        !std::memcmp(ir1.output.memory_out, q.steps[1].expected_memory_out,
                     sizeof(ir1.output.memory_out));
    c.replay_count = match1 ? 1 : 0;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_REPLAYED, 2, 1, match1, false,
            checkpoint_id);
    wm_provider_process_message tz{};
    bool terminal_export =
        match1 &&
        exchange(recovery, c.recovery_epoch, r->evaluation_id, 6, 7, 8, nullptr,
                 0, tz) &&
        tz.payload_length == sizeof(wm_provider_checkpoint_wire_payload);
    wm_provider_checkpoint_wire_payload terminal_wire{};
    if (terminal_export)
      std::memcpy(&terminal_wire, tz.payload, sizeof(terminal_wire));
    auto terminal = checkpoint;
    terminal.checkpoint_id = UINT64_C(527101);
    terminal.completed_step = terminal_wire.completed_step;
    terminal.worker_binary_identity = rm.worker_binary_identity;
    terminal.logical_request_identity = c.second_logical_request_identity;
    terminal.previous_checkpoint_identity = checkpoint_id;
    terminal.state_identity =
        cid(terminal_wire.state, terminal_wire.state_bytes);
    std::memcpy(terminal.state_sha256, terminal_wire.state_sha256, 32);
    std::memcpy(terminal.state, terminal_wire.state, terminal_wire.state_bytes);
    c.terminal_checkpoint = terminal;
    c.terminal_checkpoint_identity =
        terminal_export ? cid(&terminal, sizeof(terminal)) : 0;
    c.committed_checkpoint_count += terminal_export ? 1 : 0;
    c.checkpoint_chain_valid =
        terminal_export &&
        terminal.previous_checkpoint_identity == checkpoint_id;
    c.recovered_transcript_reproduced = match0 && match1;
    c.uninterrupted_transcript_reproduced = pc.transcript_reproduced;
    c.recovery_equivalent =
        c.recovered_transcript_reproduced && c.checkpoint_chain_valid;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_RECOVERED, 2, 1,
            c.recovery_equivalent, false, c.terminal_checkpoint_identity);
    c.published_output_count += c.recovery_equivalent ? 1 : 0;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_OUTPUT_PUBLISHED, 2, 1,
            c.recovery_equivalent, c.recovery_equivalent,
            c.terminal_checkpoint_identity);
    wm_provider_process_message bye{};
    bool shutdown = c.recovery_equivalent &&
                    exchange(recovery, c.recovery_epoch, r->evaluation_id, 8, 5,
                             6, nullptr, 0, bye);
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_SHUTDOWN, 2, 1, shutdown, false,
            c.terminal_checkpoint_identity);
    bool reaped2 = recovery.stop();
    c.worker_closed = reaped2;
    receipt(c, WM_PROVIDER_RECOVERY_EVENT_CLOSED, 2, 1, reaped2, false,
            c.terminal_checkpoint_identity);
    c.elapsed_time_ms = static_cast<uint64_t>(
        std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::steady_clock::now() - start)
            .count());
    c.total_deadline_respected = c.elapsed_time_ms <= p.total_deadline_ms;
    if (!c.recovery_equivalent || !shutdown || !reaped2)
      c.abstention_reason = WM_PROVIDER_RECOVERY_ABSTAIN_RETRY_EXHAUSTED;
    else if (!c.total_deadline_respected)
      c.abstention_reason = WM_PROVIDER_RECOVERY_ABSTAIN_DEADLINE;
#else
    c.abstention_reason = WM_PROVIDER_RECOVERY_ABSTAIN_ARTIFACT_UNAVAILABLE;
#endif
  }
  if (c.abstention_reason) {
    c.status = WM_PROVIDER_RECOVERY_ABSTAINED;
    c.abstained = 1;
    c.circuit_open =
        c.abstention_reason == WM_PROVIDER_RECOVERY_ABSTAIN_RETRY_EXHAUSTED;
  } else {
    c.status = WM_PROVIDER_RECOVERY_COMPLETE;
    c.complete = 1;
  }
  wm_provider_recovery_summary s{};
  fill(c, s);
  *out = c;
  *sum = s;
  return 0;
}
