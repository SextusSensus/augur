#include "worldmodel_live_provider_process_internal.h"

#if defined(_WIN32)

#include "worldmodel_portable_sha256.h"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <psapi.h>

#include <array>
#include <chrono>
#include <cstring>
#include <filesystem>
#include <string>
#include <vector>

namespace {
constexpr uint64_t leading = UINT64_C(0x190526A55AA55A01);
constexpr uint64_t trailing = UINT64_C(0x1905265AA55AA502);

uint64_t content_id(const void *p, size_t n) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(p), n);
}
void close_handle(HANDLE &h) {
  if (h && h != INVALID_HANDLE_VALUE) {
    CloseHandle(h);
    h = nullptr;
  }
}
bool write_all(HANDLE h, const void *p, size_t n) {
  const auto *bytes = static_cast<const unsigned char *>(p);
  size_t offset = 0;
  while (offset < n) {
    DWORD written = 0;
    const DWORD part = static_cast<DWORD>(n - offset);
    if (!WriteFile(h, bytes + offset, part, &written, nullptr) || !written)
      return false;
    offset += written;
  }
  return true;
}
enum class ReadResult { ok, timeout, closed, error };
ReadResult read_all(HANDLE h, void *p, size_t n, uint64_t timeout_ms) {
  auto *bytes = static_cast<unsigned char *>(p);
  size_t offset = 0;
  const auto deadline =
      std::chrono::steady_clock::now() + std::chrono::milliseconds(timeout_ms);
  while (offset < n) {
    if (std::chrono::steady_clock::now() >= deadline)
      return ReadResult::timeout;
    DWORD available = 0;
    if (!PeekNamedPipe(h, nullptr, 0, nullptr, &available, nullptr))
      return GetLastError() == ERROR_BROKEN_PIPE ? ReadResult::closed
                                                : ReadResult::error;
    if (!available) {
      Sleep(1);
      continue;
    }
    DWORD received = 0;
    const DWORD part = static_cast<DWORD>(n - offset);
    if (!ReadFile(h, bytes + offset, part, &received, nullptr) || !received)
      return GetLastError() == ERROR_BROKEN_PIPE ? ReadResult::closed
                                                : ReadResult::error;
    offset += received;
  }
  return ReadResult::ok;
}
bool digest(const unsigned char *p, size_t n, unsigned char out[32]) {
  std::array<unsigned char, 32> value{};
  if (!worldmodel::crypto::sha256(p, n, value))
    return false;
  std::memcpy(out, value.data(), value.size());
  return true;
}
} // namespace

bool worldmodel::live_provider_process::run_windows_locked_path(
    const char *locked_path,
    const wm_presealed_provider_process_launch_manifest &m,
    const wm_presealed_portable_model_provider_plugin_descriptor &descriptor,
    const wm_offline_inference_provider_input &input, uint64_t session_identity,
    uint64_t request_identity, uint64_t request_sequence,
    Receipt &receipt) noexcept {
  receipt = {};
  if (!locked_path || !std::memchr(locked_path, 0,
                                   WM_PROVIDER_PROCESS_PATH_BYTES) ||
      m.platform != WM_PROVIDER_PROCESS_PLATFORM_WINDOWS ||
      !session_identity || !request_identity || !request_sequence ||
      request_sequence > (UINT64_MAX - 4) / 4 ||
      m.wall_clock_timeout_ms < 10 || m.wall_clock_timeout_ms > 60000 ||
      m.process_memory_limit_bytes < 1048576 ||
      descriptor.struct_size != sizeof(descriptor) ||
      input.struct_size != sizeof(input) ||
      input.state_dimension != descriptor.state_dimension ||
      input.memory_dimension != descriptor.memory_dimension)
    return false;

  std::error_code ec;
  const std::filesystem::path worker(locked_path);
  const auto canonical_worker = std::filesystem::weakly_canonical(worker, ec);
  if (ec || !worker.is_absolute() || canonical_worker != worker.lexically_normal())
    return false;
  const auto working_directory = canonical_worker.parent_path();

  HANDLE child_stdin_read = nullptr, host_stdin_write = nullptr;
  HANDLE host_stdout_read = nullptr, child_stdout_write = nullptr;
  HANDLE job = nullptr;
  PROCESS_INFORMATION process{};
  STARTUPINFOEXA startup{};
  SIZE_T attribute_bytes = 0;
  std::vector<unsigned char> attribute_storage;
  SECURITY_ATTRIBUTES inheritable{sizeof(inheritable), nullptr, TRUE};
  bool resumed = false;
  const auto started = std::chrono::steady_clock::now();

  if (CreatePipe(&child_stdin_read, &host_stdin_write, &inheritable, 0) &&
      CreatePipe(&host_stdout_read, &child_stdout_write, &inheritable, 0)) {
    SetHandleInformation(host_stdin_write, HANDLE_FLAG_INHERIT, 0);
    SetHandleInformation(host_stdout_read, HANDLE_FLAG_INHERIT, 0);
    InitializeProcThreadAttributeList(nullptr, 1, 0, &attribute_bytes);
    attribute_storage.resize(attribute_bytes);
    startup.lpAttributeList = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(
        attribute_storage.data());
    HANDLE inherited[2] = {child_stdin_read, child_stdout_write};
    if (InitializeProcThreadAttributeList(startup.lpAttributeList, 1, 0,
                                          &attribute_bytes) &&
        UpdateProcThreadAttribute(startup.lpAttributeList, 0,
                                  PROC_THREAD_ATTRIBUTE_HANDLE_LIST, inherited,
                                  sizeof(inherited), nullptr, nullptr)) {
      startup.StartupInfo.cb = sizeof(startup);
      startup.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
      startup.StartupInfo.hStdInput = child_stdin_read;
      startup.StartupInfo.hStdOutput = child_stdout_write;
      startup.StartupInfo.hStdError = child_stdout_write;
      job = CreateJobObjectA(nullptr, nullptr);
      JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits{};
      limits.BasicLimitInformation.LimitFlags =
          JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
          JOB_OBJECT_LIMIT_ACTIVE_PROCESS | JOB_OBJECT_LIMIT_PROCESS_MEMORY;
      limits.BasicLimitInformation.ActiveProcessLimit = 1;
      limits.ProcessMemoryLimit =
          static_cast<SIZE_T>(m.process_memory_limit_bytes);
      JOBOBJECT_BASIC_UI_RESTRICTIONS ui{};
      ui.UIRestrictionsClass = JOB_OBJECT_UILIMIT_ALL;
      const bool limits_ok =
          job && SetInformationJobObject(job, JobObjectExtendedLimitInformation,
                                         &limits, sizeof(limits));
      const bool ui_ok =
          job && SetInformationJobObject(job, JobObjectBasicUIRestrictions, &ui,
                                         sizeof(ui));
      std::string command = "\"" + canonical_worker.string() + "\"";
      std::vector<char> mutable_command(command.begin(), command.end());
      mutable_command.push_back(0);
      char empty_environment[2] = {0, 0};
      const bool created =
          limits_ok && ui_ok &&
          CreateProcessA(canonical_worker.string().c_str(),
                         mutable_command.data(), nullptr, nullptr, TRUE,
                         EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW |
                             CREATE_SUSPENDED,
                         empty_environment, working_directory.string().c_str(),
                         &startup.StartupInfo, &process);
      receipt.worker_launched = created;
      if (created) {
        resumed = AssignProcessToJobObject(job, process.hProcess) &&
                  ResumeThread(process.hThread) != DWORD(-1);
        receipt.process_identity = process.dwProcessId;
      }
    }
  }
  close_handle(child_stdin_read);
  close_handle(child_stdout_write);

  bool aggregate_sequence = true, aggregate_length = true,
       aggregate_digest = true, aggregate_canaries = true;
  auto exchange = [&](uint32_t sent_type, uint64_t wire_sequence,
                      uint32_t response_type, const void *payload,
                      uint32_t payload_length,
                      wm_provider_process_message &response) {
    wm_provider_process_message request{};
    request.struct_size = sizeof(request);
    request.abi_version = WM_PROVIDER_PROCESS_ABI_VERSION;
    request.protocol_major = WM_PROVIDER_PROCESS_PROTOCOL_MAJOR;
    request.protocol_minor = WM_PROVIDER_PROCESS_PROTOCOL_MINOR;
    request.message_type = sent_type;
    request.session_id = session_identity;
    request.sequence = wire_sequence;
    request.request_id = request_identity;
    request.payload_length = payload_length;
    request.leading_canary = leading;
    request.trailing_canary = trailing;
    if (payload_length) {
      if (payload_length > sizeof(request.payload))
        return false;
      std::memcpy(request.payload, payload, payload_length);
      request.payload_identity = content_id(payload, payload_length);
      if (!digest(request.payload, payload_length, request.payload_sha256))
        return false;
    }
    const bool sent = resumed && write_all(host_stdin_write, &request,
                                           sizeof(request));
    const ReadResult received =
        sent ? read_all(host_stdout_read, &response, sizeof(response),
                        m.wall_clock_timeout_ms)
             : ReadResult::error;
    if (received == ReadResult::timeout)
      receipt.timed_out = true;
    std::array<unsigned char, 32> response_digest{};
    const bool length_ok = received == ReadResult::ok &&
                           response.payload_length <= sizeof(response.payload);
    const bool digest_ok =
        length_ok &&
        (response.payload_length == 0 ||
         (worldmodel::crypto::sha256(response.payload,
                                     response.payload_length, response_digest) &&
          !std::memcmp(response_digest.data(), response.payload_sha256,
                       response_digest.size())));
    const bool identity_ok =
        length_ok &&
        (response.payload_length == 0 ||
         response.payload_identity ==
             content_id(response.payload, response.payload_length));
    const bool sequence_ok = received == ReadResult::ok &&
                             response.session_id == session_identity &&
                             response.sequence == wire_sequence + 1 &&
                             response.request_id == request_identity;
    const bool canaries_ok = received == ReadResult::ok &&
                             response.leading_canary == leading &&
                             response.trailing_canary == trailing;
    aggregate_sequence = aggregate_sequence && sequence_ok;
    aggregate_length = aggregate_length && length_ok;
    aggregate_digest = aggregate_digest && digest_ok;
    aggregate_canaries = aggregate_canaries && canaries_ok;
    return received == ReadResult::ok &&
           response.struct_size == sizeof(response) &&
           response.abi_version == WM_PROVIDER_PROCESS_ABI_VERSION &&
           response.protocol_major == WM_PROVIDER_PROCESS_PROTOCOL_MAJOR &&
           response.protocol_minor == WM_PROVIDER_PROCESS_PROTOCOL_MINOR &&
           response.message_type == response_type && sequence_ok && length_ok &&
           digest_ok && identity_ok && canaries_ok;
  };

  wm_provider_process_message ready{};
  receipt.ready_received =
      exchange(WM_PROVIDER_PROCESS_MESSAGE_HELLO, request_sequence * 4,
               WM_PROVIDER_PROCESS_MESSAGE_READY, &descriptor,
               sizeof(descriptor), ready);
  wm_provider_process_message result_message{};
  receipt.request_sent = receipt.ready_received;
  receipt.response_received =
      receipt.request_sent &&
      exchange(WM_PROVIDER_PROCESS_MESSAGE_INFER, request_sequence * 4 + 2,
               WM_PROVIDER_PROCESS_MESSAGE_RESULT, &input, sizeof(input),
               result_message) &&
      result_message.payload_length == sizeof(receipt.result);
  if (receipt.response_received)
    std::memcpy(&receipt.result, result_message.payload, sizeof(receipt.result));
  wm_provider_process_message goodbye{};
  receipt.shutdown_sent = receipt.response_received;
  const bool shutdown =
      receipt.shutdown_sent &&
      exchange(WM_PROVIDER_PROCESS_MESSAGE_SHUTDOWN, request_sequence * 4 + 4,
               WM_PROVIDER_PROCESS_MESSAGE_BYE, nullptr, 0, goodbye);
  receipt.sequence_valid = aggregate_sequence;
  receipt.length_valid = aggregate_length;
  receipt.digest_valid = aggregate_digest;
  receipt.canaries_valid = aggregate_canaries;
  close_handle(host_stdin_write);

  if (process.hProcess) {
    DWORD waited = WaitForSingleObject(
        process.hProcess,
        receipt.timed_out ? 0 : static_cast<DWORD>(m.wall_clock_timeout_ms));
    if (waited == WAIT_TIMEOUT) {
      receipt.timed_out = true;
      if (job)
        TerminateJobObject(job, 124);
      waited = WaitForSingleObject(process.hProcess, 5000);
    }
    receipt.worker_exited = waited == WAIT_OBJECT_0;
    receipt.worker_reaped = receipt.worker_exited;
    PROCESS_MEMORY_COUNTERS memory{};
    receipt.resources_accounted =
        receipt.worker_reaped &&
        GetProcessMemoryInfo(process.hProcess, &memory, sizeof(memory)) != 0;
    receipt.peak_memory_bytes =
        receipt.resources_accounted ? memory.PeakWorkingSetSize : 0;
  }
  close_handle(process.hThread);
  close_handle(process.hProcess);
  close_handle(host_stdout_read);
  if (startup.lpAttributeList)
    DeleteProcThreadAttributeList(startup.lpAttributeList);
  close_handle(job);
  receipt.elapsed_time_ns = static_cast<uint64_t>(
      std::chrono::duration_cast<std::chrono::nanoseconds>(
          std::chrono::steady_clock::now() - started)
          .count());
  return shutdown && receipt.worker_reaped && receipt.resources_accounted &&
         !receipt.timed_out;
}

#endif
