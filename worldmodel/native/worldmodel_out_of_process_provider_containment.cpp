#include "worldmodel_out_of_process_provider_containment.h"
#include "worldmodel_linux_provider_process_internal.h"
#include "worldmodel_portable_sha256.h"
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
#include <psapi.h>
#endif
namespace {
constexpr uint32_t INVALID = 1, ALIAS = 7;
constexpr uint64_t LEADING = UINT64_C(0x190526A55AA55A01),
                   TRAILING = UINT64_C(0x1905265AA55AA502);
thread_local wm_provider_process_certificate scratch;
bool overlap(const void *a, size_t an, const void *b, size_t bn) {
  auto x = reinterpret_cast<uintptr_t>(a), y = reinterpret_cast<uintptr_t>(b);
  return x < y + bn && y < x + an;
}
uint64_t cid(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
template <size_t N> bool fixed(const char (&a)[N], std::string &s) {
  const void *z = std::memchr(a, 0, N);
  if (!z)
    return false;
  s.assign(a, static_cast<const char *>(z) - a);
  return !s.empty();
}
bool contained(const std::filesystem::path &r, const std::filesystem::path &t) {
  auto a = r.begin(), b = t.begin();
  for (; a != r.end(); ++a, ++b)
    if (b == t.end() || *a != *b)
      return false;
  return true;
}
bool bytes(const std::filesystem::path &p, std::vector<unsigned char> &v) {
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
#if defined(_WIN32)
bool sha(const unsigned char *p, size_t n, std::array<unsigned char, 32> &out) {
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
    ok =
        BCryptCreateHash(a, &h, obj.data(), os, nullptr, 0, 0) >= 0 &&
        BCryptHashData(h, const_cast<PUCHAR>(p), static_cast<ULONG>(n), 0) >=
            0 &&
        BCryptFinishHash(h, out.data(), static_cast<ULONG>(out.size()), 0) >= 0;
  }
  if (h)
    BCryptDestroyHash(h);
  if (a)
    BCryptCloseAlgorithmProvider(a, 0);
  return ok;
}
bool write_exact(HANDLE h, const void *p, DWORD n) {
  DWORD done = 0;
  return WriteFile(h, p, n, &done, nullptr) && done == n;
}
enum class ReadResult { ok, timeout, closed, error };
ReadResult read_exact(HANDLE h, void *p, DWORD n, uint64_t timeout) {
  auto start = std::chrono::steady_clock::now();
  for (;;) {
    DWORD available = 0;
    if (!PeekNamedPipe(h, nullptr, 0, nullptr, &available, nullptr))
      return GetLastError() == ERROR_BROKEN_PIPE ? ReadResult::closed
                                                 : ReadResult::error;
    if (available >= n) {
      DWORD done = 0;
      return ReadFile(h, p, n, &done, nullptr) && done == n ? ReadResult::ok
                                                            : ReadResult::error;
    }
    auto e = std::chrono::duration_cast<std::chrono::milliseconds>(
                 std::chrono::steady_clock::now() - start)
                 .count();
    if (static_cast<uint64_t>(e) >= timeout)
      return ReadResult::timeout;
    Sleep(1);
  }
}
thread_local DWORD observed_worker_exit_code = STILL_ACTIVE;
void closeh(HANDLE &h) {
  if (h && h != INVALID_HANDLE_VALUE) {
    DWORD code = STILL_ACTIVE;
    if (GetExitCodeProcess(h, &code))
      observed_worker_exit_code = code;
    CloseHandle(h);
  }
  h = nullptr;
}
#endif
bool predecessor(const wm_offline_plugin_loader_certificate &c,
                 const wm_offline_plugin_loader_summary &s) {
  return c.struct_size == sizeof(c) && c.abi_version == 189 &&
         c.accepted == 1 && c.complete == 1 && !c.abstained &&
         c.valid_positive_load && c.library_unloaded && c.file_unchanged &&
         !c.process_isolation_proven && !c.sandboxing_proven &&
         !c.execution_authorized && s.struct_size == sizeof(s) &&
         s.abi_version == 189 && s.status == c.status &&
         s.accepted == c.accepted && s.complete == c.complete &&
         s.valid_positive_load == c.valid_positive_load &&
         s.evaluation_id == c.evaluation_id && !s.process_isolation_proven &&
         !s.sandboxing_proven && !s.execution_authorized;
}
#if defined(_WIN32)
void event(wm_provider_process_certificate &c, uint32_t type, bool ok) {
  auto &e = c.events[c.event_count];
  e.sequence = c.event_count;
  e.event_type = type;
  e.succeeded = ok;
  e.session_id = c.session_id;
  e.process_identity =
      cid(&c.worker_binary_identity,
          sizeof(c.worker_binary_identity) + sizeof(c.protocol_identity));
  e.event_identity = cid(&e, sizeof(e) - sizeof(e.event_identity));
  ++c.event_count;
}
#endif
void fill(const wm_provider_process_certificate &c,
          wm_provider_process_summary &s) {
  std::memset(&s, 0, sizeof(s));
  s.struct_size = sizeof(s);
  s.abi_version = 190;
  s.status = c.status;
  s.accepted = c.accepted;
  s.complete = c.complete;
  s.abstained = c.abstained;
  s.proposal_only = 1;
  s.abstention_reason = c.abstention_reason;
  s.target_class = c.target_class;
  s.event_count = c.event_count;
  s.message_count = c.message_count;
  s.predecessor_loader_valid = c.predecessor_loader_valid;
  s.launch_manifest_valid = c.launch_manifest_valid;
  s.path_policy_valid = c.path_policy_valid;
  s.worker_launched = c.worker_launched;
  s.ready_received = c.ready_received;
  s.transcript_reproduced = c.transcript_reproduced;
  s.worker_exited = c.worker_exited;
  s.worker_reaped = c.worker_reaped;
  s.host_survived = c.host_survived;
  s.protocol_valid = c.protocol_valid;
  s.resource_accounting_valid = c.resource_accounting_valid;
  s.recovery_valid = c.recovery_valid;
  s.evaluation_id = c.evaluation_id;
  s.loader_evaluation_id = c.loader_evaluation_id;
  s.launch_manifest_id = c.launch_manifest_id;
  s.provider_bundle_identity = c.provider_bundle_identity;
  s.worker_binary_identity = c.worker_binary_identity;
  s.protocol_identity = c.protocol_identity;
  s.session_id = c.session_id;
  s.process_identity = c.process_identity;
  s.elapsed_time_ms = c.elapsed_time_ms;
  s.peak_memory_bytes = c.peak_memory_bytes;
}
} // namespace
extern "C" uint32_t
wm_run_out_of_process_provider(const wm_provider_process_request *r,
                               wm_provider_process_certificate *out,
                               wm_provider_process_summary *sum) {
#if defined(_WIN32)
  observed_worker_exit_code = STILL_ACTIVE;
#endif
  if (!r || !out || !sum || !r->loader_certificate || !r->loader_summary ||
      !r->loader_request || !r->launch_manifest)
    return INVALID;
  if (r->struct_size != sizeof(*r) || r->abi_version != 190 ||
      r->proposal_only != 1 || !r->evaluation_revision || !r->event_capacity ||
      r->event_capacity > 8 || !r->message_capacity ||
      r->message_capacity > 8 || r->reserved0 || r->reserved1 ||
      !r->evaluation_evidence_hash || !r->evaluation_id ||
      !r->evaluation_provenance_hash)
    return INVALID;
  const uint64_t expected[] = {r->expected_loader_certificate_identity,
                               r->expected_loader_summary_identity,
                               r->expected_launch_manifest_identity,
                               r->expected_provider_bundle_identity,
                               r->expected_worker_binary_identity,
                               r->expected_protocol_identity,
                               r->expected_launcher_implementation_identity,
                               r->expected_launcher_toolchain_identity,
                               r->expected_operating_system_policy_identity,
                               r->expected_resource_policy_identity};
  for (auto x : expected)
    if (!x)
      return INVALID;
  const void *in[] = {r, r->loader_certificate, r->loader_summary,
                      r->loader_request, r->launch_manifest};
  const size_t ns[] = {sizeof(*r), sizeof(*r->loader_certificate),
                       sizeof(*r->loader_summary), sizeof(*r->loader_request),
                       sizeof(*r->launch_manifest)};
  if (overlap(out, sizeof(*out), sum, sizeof(*sum)))
    return ALIAS;
  for (size_t i = 0; i < 5; ++i)
    if (overlap(out, sizeof(*out), in[i], ns[i]) ||
        overlap(sum, sizeof(*sum), in[i], ns[i]))
      return ALIAS;
  const auto &lc = *r->loader_certificate;
  const auto &ls = *r->loader_summary;
  const auto &lr = *r->loader_request;
  const auto &m = *r->launch_manifest;
  if (cid(&lc, sizeof(lc)) != expected[0] ||
      cid(&ls, sizeof(ls)) != expected[1] ||
      cid(&m, sizeof(m)) != expected[2] || !predecessor(lc, ls) ||
      lr.struct_size != sizeof(lr) || lr.abi_version != 189 ||
      !lr.plugin_descriptor || !lr.transcript_suite || !lr.bundle_manifest ||
      cid(lr.bundle_manifest, sizeof(*lr.bundle_manifest)) != expected[3] ||
      lc.plugin_descriptor_identity !=
          cid(lr.plugin_descriptor, sizeof(*lr.plugin_descriptor)) ||
      lc.transcript_suite_identity !=
          cid(lr.transcript_suite, sizeof(*lr.transcript_suite)))
    return INVALID;
  if (m.struct_size != sizeof(m) || m.abi_version != 190 ||
      m.proposal_only != 1 || !m.revision || m.worker_available > 1 ||
      m.immutable_during_session != 1 || m.protocol_major != 1 ||
      m.protocol_minor != 0 || m.endpoint_count != 2 ||
      m.inherit_only_declared_endpoints != 1 || m.network_handle_inheritance ||
      m.device_handle_inheritance || m.actuator_handle_inheritance ||
      m.controller_handle_inheritance || m.hardware_handle_inheritance ||
      m.environment_resolution_disabled != 1 ||
      m.directory_search_disabled != 1 ||
      m.working_directory_inheritance_disabled != 1 ||
      m.child_process_creation_disabled != 1 || m.breakaway_disabled != 1 ||
      m.kill_on_host_close_requested != 1 || m.memory_limit_requested != 1 ||
      m.active_process_limit_requested != 1 ||
      m.ui_restrictions_requested != 1 || m.reserved0 || m.reserved1 ||
      !m.evidence_hash || !m.launch_manifest_id || !m.provenance_hash ||
      !m.sealing_identity || m.loader_certificate_identity != expected[0] ||
      m.loader_summary_identity != expected[1] ||
      m.provider_bundle_identity != expected[3] ||
      m.worker_binary_identity != expected[4] ||
      m.protocol_identity != expected[5] ||
      m.launcher_implementation_identity != expected[6] ||
      m.launcher_toolchain_identity != expected[7] ||
      m.operating_system_policy_identity != expected[8] ||
      m.resource_policy_identity != expected[9] || !m.worker_file_length ||
      m.wall_clock_timeout_ms < 10 || m.wall_clock_timeout_ms > 60000 ||
      m.process_memory_limit_bytes < 1048576 ||
      m.message_size_limit_bytes != sizeof(wm_provider_process_message) ||
      m.request_count_limit < 3 || m.request_count_limit > 8)
    return INVALID;
  auto &c = scratch;
  std::memset(&c, 0, sizeof(c));
  c.struct_size = sizeof(c);
  c.abi_version = 190;
  c.accepted = 1;
  c.evaluation_revision = r->evaluation_revision;
  c.target_class = lc.target_class;
  c.predecessor_loader_valid = 1;
  c.identity_consistent = 1;
  c.launch_manifest_valid = 1;
  c.host_survived = 1;
  c.host_output_untouched_on_rejection = 1;
  c.no_provider_pointer_in_host = 1;
  c.evaluation_evidence_hash = r->evaluation_evidence_hash;
  c.evaluation_id = r->evaluation_id;
  c.evaluation_provenance_hash = r->evaluation_provenance_hash;
  c.loader_certificate_identity = expected[0];
  c.loader_evaluation_id = lc.evaluation_id;
  c.launch_manifest_identity = expected[2];
  c.launch_manifest_id = m.launch_manifest_id;
  c.provider_bundle_identity = expected[3];
  c.worker_binary_identity = expected[4];
  c.protocol_identity = expected[5];
  c.launcher_implementation_identity = expected[6];
  c.launcher_toolchain_identity = expected[7];
  c.operating_system_policy_identity = expected[8];
  c.resource_policy_identity = expected[9];
  c.session_id = r->evaluation_id + UINT64_C(190000);
  c.process_identity =
      cid(&c.worker_binary_identity,
          sizeof(c.worker_binary_identity) + sizeof(c.protocol_identity));
  c.sealing_identity = m.sealing_identity;
  if (r->event_capacity < 8 || r->message_capacity < 8)
    c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_CAPACITY;
  else if (!m.worker_available)
    c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_WORKER_UNAVAILABLE;
  else {
    std::string rs, ps;
    bool strings =
        fixed(m.canonical_bundle_root, rs) && fixed(m.relative_worker_path, ps);
    std::filesystem::path root = rs, rel = ps, target;
    bool relok = strings && !rel.is_absolute();
    if (relok)
      for (const auto &part : rel)
        if (part == ".." || part == ".")
          relok = false;
    std::error_code ec;
    auto canon = std::filesystem::weakly_canonical(root, ec);
    bool canonok =
        !ec && root.is_absolute() && canon == root.lexically_normal();
    target = std::filesystem::weakly_canonical(canon / rel, ec);
    c.path_policy_valid = relok && canonok && !ec && contained(canon, target) &&
                          !std::filesystem::is_symlink(
                              std::filesystem::symlink_status(target, ec));
    std::vector<unsigned char> raw;
    c.before_length_valid = c.path_policy_valid && bytes(target, raw) &&
                            raw.size() == m.worker_file_length;
#if defined(_WIN32)
    std::array<unsigned char, 32> bh{};
    c.before_sha256_valid = c.before_length_valid &&
                            sha(raw.data(), raw.size(), bh) &&
                            std::memcmp(bh.data(), m.worker_sha256, 32) == 0;
    std::memcpy(c.before_sha256, bh.data(), 32);
    bool eligible = c.before_sha256_valid &&
                    m.platform == WM_PROVIDER_PROCESS_PLATFORM_WINDOWS;
    HANDLE ci = nullptr, piw = nullptr, por = nullptr, co = nullptr,
           job = nullptr;
    PROCESS_INFORMATION proc{};
    STARTUPINFOEXA si{};
    SIZE_T as = 0;
    std::vector<unsigned char> ab;
    auto start = std::chrono::steady_clock::now();
    bool resumed = false, timed = false;
    SECURITY_ATTRIBUTES sa{sizeof(sa), nullptr, TRUE};
    if (eligible && CreatePipe(&ci, &piw, &sa, 0) &&
        CreatePipe(&por, &co, &sa, 0)) {
      SetHandleInformation(piw, HANDLE_FLAG_INHERIT, 0);
      SetHandleInformation(por, HANDLE_FLAG_INHERIT, 0);
      InitializeProcThreadAttributeList(nullptr, 1, 0, &as);
      ab.resize(as);
      si.lpAttributeList =
          reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(ab.data());
      HANDLE handles[2] = {ci, co};
      if (InitializeProcThreadAttributeList(si.lpAttributeList, 1, 0, &as) &&
          UpdateProcThreadAttribute(si.lpAttributeList, 0,
                                    PROC_THREAD_ATTRIBUTE_HANDLE_LIST, handles,
                                    sizeof(handles), nullptr, nullptr)) {
        si.StartupInfo.cb = sizeof(si);
        si.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
        si.StartupInfo.hStdInput = ci;
        si.StartupInfo.hStdOutput = co;
        si.StartupInfo.hStdError = co;
        job = CreateJobObjectA(nullptr, nullptr);
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};
        lim.BasicLimitInformation.LimitFlags =
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
            JOB_OBJECT_LIMIT_ACTIVE_PROCESS | JOB_OBJECT_LIMIT_PROCESS_MEMORY;
        lim.BasicLimitInformation.ActiveProcessLimit = 1;
        lim.ProcessMemoryLimit =
            static_cast<SIZE_T>(m.process_memory_limit_bytes);
        bool lok = job && SetInformationJobObject(
                              job, JobObjectExtendedLimitInformation, &lim,
                              sizeof(lim));
        JOBOBJECT_BASIC_UI_RESTRICTIONS ui{};
        ui.UIRestrictionsClass = JOB_OBJECT_UILIMIT_ALL;
        bool uok =
            job && SetInformationJobObject(job, JobObjectBasicUIRestrictions,
                                           &ui, sizeof(ui));
        std::string command = "\"" + target.string() + "\"";
        std::vector<char> cmd(command.begin(), command.end());
        cmd.push_back(0);
        char env[2] = {0, 0};
        bool made =
            lok && uok &&
            CreateProcessA(target.string().c_str(), cmd.data(), nullptr,
                           nullptr, TRUE,
                           EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW |
                               CREATE_SUSPENDED,
                           env, canon.string().c_str(), &si.StartupInfo, &proc);
        c.worker_launched = made;
        c.kill_on_host_close_applied = lok;
        c.memory_limit_applied = lok;
        c.active_process_limit_applied = lok;
        c.ui_restrictions_applied = uok;
        c.no_ambient_handle_inheritance = made;
        event(c, WM_PROVIDER_PROCESS_EVENT_LAUNCH, made);
        if (made) {
          resumed = AssignProcessToJobObject(job, proc.hProcess) &&
                    ResumeThread(proc.hThread) != DWORD(-1);
          c.process_identity = proc.dwProcessId;
        }
      }
    }
    closeh(ci);
    closeh(co);
    auto exchange = [&](uint32_t st, uint64_t seq, uint32_t rt,
                        const void *payload, uint32_t length,
                        wm_provider_process_message &z) {
      wm_provider_process_message q{};
      q.struct_size = sizeof(q);
      q.abi_version = 190;
      q.protocol_major = 1;
      q.message_type = st;
      q.session_id = c.session_id;
      q.sequence = seq;
      q.request_id = r->evaluation_id;
      q.payload_length = length;
      q.leading_canary = LEADING;
      q.trailing_canary = TRAILING;
      if (length) {
        std::memcpy(q.payload, payload, length);
        q.payload_identity = cid(payload, length);
        std::array<unsigned char, 32> qd{};
        if (sha(q.payload, length, qd))
          std::memcpy(q.payload_sha256, qd.data(), 32);
      }
      bool sent = resumed && write_exact(piw, &q, sizeof(q));
      ++c.messages_sent;
      ++c.message_count;
      auto rr = sent ? read_exact(por, &z, sizeof(z), m.wall_clock_timeout_ms)
                     : ReadResult::error;
      if (rr == ReadResult::timeout)
        timed = true;
      std::array<unsigned char, 32> digest{};
      bool digest_ok = z.payload_length == 0 ||
                       (z.payload_length <= 256 &&
                        sha(z.payload, z.payload_length, digest) &&
                        std::memcmp(digest.data(), z.payload_sha256, 32) == 0);
      bool valid = rr == ReadResult::ok && z.struct_size == sizeof(z) &&
                   z.abi_version == 190 && z.protocol_major == 1 &&
                   z.protocol_minor == 0 && z.message_type == rt &&
                   z.session_id == c.session_id && z.sequence == seq + 1 &&
                   z.request_id == r->evaluation_id &&
                   z.payload_length <= 256 && z.leading_canary == LEADING &&
                   z.trailing_canary == TRAILING && digest_ok;
      if (rr == ReadResult::ok) {
        ++c.messages_received;
        ++c.message_count;
      }
      c.sequence_valid = valid;
      c.length_valid = valid;
      c.canaries_valid = valid;
      c.digest_valid = digest_ok;
      return valid;
    };
    if (c.worker_launched) {
      wm_provider_process_message z{};
      c.ready_received = exchange(1, 0, 2, lr.plugin_descriptor,
                                  sizeof(*lr.plugin_descriptor), z);
      event(c, WM_PROVIDER_PROCESS_EVENT_READY, c.ready_received);
      bool requests_ok = c.ready_received, responses_ok = c.ready_received,
           states_distinct = false;
      std::array<unsigned char, 32> prior_state{};
      const auto &suite = *lr.transcript_suite;
      if (suite.step_count != 2 ||
          suite.state_dimension != lr.plugin_descriptor->state_dimension ||
          suite.action_dimension != lr.plugin_descriptor->action_dimension ||
          suite.memory_dimension != lr.plugin_descriptor->memory_dimension) {
        requests_ok = false;
        responses_ok = false;
      }
      for (uint32_t i = 0; i < 2 && requests_ok; ++i) {
        wm_offline_inference_provider_input input{};
        input.struct_size = sizeof(input);
        input.state_dimension = suite.state_dimension;
        input.memory_dimension = suite.memory_dimension;
        input.step_index = i;
        std::memcpy(input.canonical_state,
                    suite.steps[i].expected_canonical_state,
                    sizeof(input.canonical_state));
        std::memcpy(input.memory_in, suite.steps[i].expected_memory_in,
                    sizeof(input.memory_in));
        wm_provider_process_message rz{};
        bool ok = exchange(3, 2 + 2 * i, 4, &input, sizeof(input), rz);
        requests_ok = requests_ok && ok;
        if (ok &&
            rz.payload_length == sizeof(wm_provider_process_infer_result)) {
          wm_provider_process_infer_result result{};
          std::memcpy(&result, rz.payload, sizeof(result));
          bool match =
              result.output.struct_size == sizeof(result.output) &&
              result.output.action_dimension == suite.action_dimension &&
              result.output.memory_dimension == suite.memory_dimension &&
              !std::memcmp(result.output.canonical_action,
                           suite.steps[i].expected_canonical_action,
                           sizeof(result.output.canonical_action)) &&
              !std::memcmp(result.output.memory_out,
                           suite.steps[i].expected_memory_out,
                           sizeof(result.output.memory_out)) &&
              result.provider_state_bytes ==
                  lr.plugin_descriptor->required_state_bytes;
          responses_ok = responses_ok && match;
          if (i)
            states_distinct =
                std::memcmp(prior_state.data(), result.provider_state_sha256,
                            32) != 0;
          std::memcpy(prior_state.data(), result.provider_state_sha256, 32);
        } else
          responses_ok = false;
      }
      c.request_sent = requests_ok;
      event(c, WM_PROVIDER_PROCESS_EVENT_REQUEST, requests_ok);
      c.response_received = responses_ok;
      c.transcript_reproduced = responses_ok && states_distinct;
      event(c, WM_PROVIDER_PROCESS_EVENT_RESPONSE, c.transcript_reproduced);
      wm_provider_process_message bye_msg{};
      c.shutdown_sent = c.transcript_reproduced;
      bool bye = c.shutdown_sent && exchange(5, 6, 6, nullptr, 0, bye_msg);
      event(c, WM_PROVIDER_PROCESS_EVENT_SHUTDOWN, c.shutdown_sent);
      event(c, WM_PROVIDER_PROCESS_EVENT_EXIT, bye);
      c.protocol_valid = c.ready_received && requests_ok && responses_ok && bye;
      closeh(piw);
      DWORD w = WaitForSingleObject(
          proc.hProcess,
          timed ? 0 : static_cast<DWORD>(m.wall_clock_timeout_ms));
      if (w == WAIT_TIMEOUT) {
        timed = true;
        TerminateJobObject(job, 124);
        w = WaitForSingleObject(proc.hProcess, 5000);
      }
      c.worker_exited = w == WAIT_OBJECT_0;
      c.worker_reaped = c.worker_exited;
      c.terminated_exactly_once = c.worker_exited;
      PROCESS_MEMORY_COUNTERS pm{};
      c.resource_accounting_valid =
          GetProcessMemoryInfo(proc.hProcess, &pm, sizeof(pm)) != 0;
      c.peak_memory_bytes =
          c.resource_accounting_valid ? pm.PeakWorkingSetSize : 0;
      event(c, WM_PROVIDER_PROCESS_EVENT_ACCOUNT, c.resource_accounting_valid);
      event(c, WM_PROVIDER_PROCESS_EVENT_CLOSE, c.worker_reaped);
      closeh(proc.hThread);
      closeh(proc.hProcess);
    }
    closeh(piw);
    closeh(por);
    if (si.lpAttributeList)
      DeleteProcThreadAttributeList(si.lpAttributeList);
    closeh(job);
    c.elapsed_time_ms = static_cast<uint64_t>(
        std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::steady_clock::now() - start)
            .count());
    std::vector<unsigned char> after;
    std::array<unsigned char, 32> ah{};
    if (bytes(target, after) && sha(after.data(), after.size(), ah))
      std::memcpy(c.after_sha256, ah.data(), 32);
    c.recovery_valid = c.host_survived && c.worker_reaped;
    if (timed)
      c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_TIMEOUT;
    else if (!c.worker_launched)
      c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_LAUNCH_DENIED;
#else
    std::array<unsigned char, 32> bh{};
    c.before_sha256_valid =
        c.before_length_valid &&
        worldmodel::crypto::sha256(raw.data(), raw.size(), bh) &&
        std::memcmp(bh.data(), m.worker_sha256, bh.size()) == 0;
    std::memcpy(c.before_sha256, bh.data(), bh.size());
    const bool eligible = c.before_sha256_valid &&
                          m.platform == WM_PROVIDER_PROCESS_PLATFORM_LINUX;
    if (!eligible || !worldmodel_run_linux_authenticated_provider(*r, c)) {
      c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_LAUNCH_DENIED;
    } else {
      std::vector<unsigned char> after;
      std::array<unsigned char, 32> ah{};
      if (bytes(target, after) &&
          worldmodel::crypto::sha256(after.data(), after.size(), ah))
        std::memcpy(c.after_sha256, ah.data(), ah.size());
    }
#endif
#if defined(_WIN32)
    if (!c.before_sha256_valid &&
        c.abstention_reason == WM_PROVIDER_PROCESS_ABSTAIN_LAUNCH_DENIED)
      c.abstention_reason = 0;
    if (observed_worker_exit_code == UINT32_C(125))
      c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_RESOURCE;
#endif
  }
  if (c.abstention_reason) {
    c.status = WM_PROVIDER_PROCESS_ABSTAINED;
    c.abstained = 1;
  } else {
    c.status = WM_PROVIDER_PROCESS_COMPLETE;
    c.complete = 1;
  }
  wm_provider_process_summary s{};
  fill(c, s);
  *out = c;
  *sum = s;
  return 0;
}
