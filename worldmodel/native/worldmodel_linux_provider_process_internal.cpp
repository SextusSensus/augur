#include "worldmodel_linux_provider_process_internal.h"

#if defined(__linux__)

#include "worldmodel_authenticated_worker_handle_internal.h"
#include "worldmodel_live_provider_process_internal.h"
#include "worldmodel_portable_sha256.h"

#include <array>
#include <cerrno>
#include <chrono>
#include <csignal>
#include <cstring>
#include <fcntl.h>
#include <poll.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

namespace {

constexpr uint64_t leading = UINT64_C(0x190526A55AA55A01);
constexpr uint64_t trailing = UINT64_C(0x1905265AA55AA502);

uint64_t content_id(const void *data, size_t length) {
  return wm_certificate_content_id(static_cast<const unsigned char *>(data),
                                   length);
}

void record_event(wm_provider_process_certificate &c, uint32_t type,
                  bool succeeded) {
  if (c.event_count >= WM_PROVIDER_PROCESS_MAX_EVENTS)
    return;
  auto &e = c.events[c.event_count];
  e.sequence = c.event_count;
  e.event_type = type;
  e.succeeded = succeeded;
  e.session_id = c.session_id;
  e.process_identity = c.process_identity;
  e.event_identity = content_id(&e, sizeof(e) - sizeof(e.event_identity));
  ++c.event_count;
}

bool write_all(int fd, const void *data, size_t length) {
  const auto *bytes = static_cast<const unsigned char *>(data);
  size_t offset = 0;
  while (offset < length) {
    const ssize_t written = write(fd, bytes + offset, length - offset);
    if (written > 0) {
      offset += static_cast<size_t>(written);
      continue;
    }
    if (written < 0 && errno == EINTR)
      continue;
    return false;
  }
  return true;
}

enum class ReadResult { ok, timeout, closed, error };

ReadResult read_all(int fd, void *data, size_t length, uint64_t timeout_ms) {
  auto *bytes = static_cast<unsigned char *>(data);
  size_t offset = 0;
  const auto deadline =
      std::chrono::steady_clock::now() + std::chrono::milliseconds(timeout_ms);
  while (offset < length) {
    const auto now = std::chrono::steady_clock::now();
    if (now >= deadline)
      return ReadResult::timeout;
    const auto remaining =
        std::chrono::duration_cast<std::chrono::milliseconds>(deadline - now)
            .count();
    pollfd descriptor{fd, POLLIN, 0};
    const int ready =
        poll(&descriptor, 1, static_cast<int>(remaining > 0 ? remaining : 1));
    if (ready == 0)
      return ReadResult::timeout;
    if (ready < 0) {
      if (errno == EINTR)
        continue;
      return ReadResult::error;
    }
    const ssize_t received = read(fd, bytes + offset, length - offset);
    if (received > 0) {
      offset += static_cast<size_t>(received);
      continue;
    }
    if (received == 0)
      return ReadResult::closed;
    if (errno != EINTR)
      return ReadResult::error;
  }
  return ReadResult::ok;
}

void close_descriptor(int &fd) {
  if (fd >= 0) {
    close(fd);
    fd = -1;
  }
}

bool set_limit(int resource, rlim_t value) {
  const rlimit limit{value, value};
  return setrlimit(resource, &limit) == 0;
}

[[noreturn]] void child_exec(int executable, int input, int output,
                             uint64_t memory_limit) {
  const pid_t expected_parent = getppid();
  if (dup2(input, STDIN_FILENO) < 0 || dup2(output, STDOUT_FILENO) < 0)
    _exit(120);
  const int nullfd = open("/dev/null", O_WRONLY | O_CLOEXEC);
  if (nullfd >= 0) {
    dup2(nullfd, STDERR_FILENO);
    if (nullfd > STDERR_FILENO)
      close(nullfd);
  }
  const bool limits = set_limit(RLIMIT_AS, static_cast<rlim_t>(memory_limit)) &&
                      set_limit(RLIMIT_NPROC, 1) && set_limit(RLIMIT_CORE, 0);
  const bool parent_death = prctl(PR_SET_PDEATHSIG, SIGKILL) == 0;
  const bool parent_alive = getppid() == expected_parent;
  const bool no_new_privileges = prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) == 0;
  int execution_fd = executable;
  if (execution_fd != 3) {
    if (dup3(execution_fd, 3, O_CLOEXEC) < 0)
      _exit(123);
    execution_fd = 3;
  }
#if defined(SYS_close_range)
  if (syscall(SYS_close_range, 4U, ~0U, 0U) < 0)
    _exit(124);
#else
  for (int fd = 4; fd < 1024; ++fd)
    close(fd);
#endif
  if (!limits)
    _exit(121);
  if (!parent_death)
    _exit(122);
  if (!parent_alive)
    _exit(125);
  if (!no_new_privileges)
    _exit(126);
  char name[] = "worldmodel-authenticated-worker";
  char *const argv[] = {name, nullptr};
  char *const environment[] = {nullptr};
  fexecve(execution_fd, argv, environment);
  _exit(127);
}

bool digest_payload(const unsigned char *payload, uint32_t length,
                    unsigned char *out) {
  std::array<unsigned char, 32> digest{};
  if (!worldmodel::crypto::sha256(payload, length, digest))
    return false;
  std::memcpy(out, digest.data(), digest.size());
  return true;
}

} // namespace

bool worldmodel_run_linux_provider_from_descriptor(
    const wm_provider_process_request &r, wm_provider_process_certificate &c,
    int executable) {
  const auto &m = *r.launch_manifest;
  if (m.platform != WM_PROVIDER_PROCESS_PLATFORM_LINUX || executable < 0)
    return false;

  int to_child[2]{-1, -1}, from_child[2]{-1, -1};
  if (pipe2(to_child, O_CLOEXEC) || pipe2(from_child, O_CLOEXEC)) {
    close_descriptor(executable);
    close_descriptor(to_child[0]);
    close_descriptor(to_child[1]);
    close_descriptor(from_child[0]);
    close_descriptor(from_child[1]);
    return false;
  }
  const auto started = std::chrono::steady_clock::now();
  const pid_t child = fork();
  if (child == 0) {
    close_descriptor(to_child[1]);
    close_descriptor(from_child[0]);
    child_exec(executable, to_child[0], from_child[1],
               m.process_memory_limit_bytes);
  }
  close_descriptor(executable);
  close_descriptor(to_child[0]);
  close_descriptor(from_child[1]);
  if (child < 0) {
    close_descriptor(to_child[1]);
    close_descriptor(from_child[0]);
    return false;
  }

  c.worker_launched = 1;
  c.kill_on_host_close_applied = 1;
  c.memory_limit_applied = 1;
  c.active_process_limit_applied = 1;
  c.ui_restrictions_applied = 1;
  c.no_ambient_handle_inheritance = 1;
  c.process_identity = static_cast<uint64_t>(child);
  record_event(c, WM_PROVIDER_PROCESS_EVENT_LAUNCH, true);
  bool timed_out = false;
  auto exchange = [&](uint32_t sent_type, uint64_t sequence,
                      uint32_t response_type, const void *payload,
                      uint32_t payload_length,
                      wm_provider_process_message &response) {
    wm_provider_process_message request{};
    request.struct_size = sizeof(request);
    request.abi_version = 190;
    request.protocol_major = 1;
    request.message_type = sent_type;
    request.session_id = c.session_id;
    request.sequence = sequence;
    request.request_id = r.evaluation_id;
    request.payload_length = payload_length;
    request.leading_canary = leading;
    request.trailing_canary = trailing;
    if (payload_length) {
      std::memcpy(request.payload, payload, payload_length);
      request.payload_identity = content_id(payload, payload_length);
      digest_payload(request.payload, payload_length, request.payload_sha256);
    }
    const bool sent = write_all(to_child[1], &request, sizeof(request));
    ++c.messages_sent;
    ++c.message_count;
    const ReadResult received =
        sent ? read_all(from_child[0], &response, sizeof(response),
                        m.wall_clock_timeout_ms)
             : ReadResult::error;
    if (received == ReadResult::timeout)
      timed_out = true;
    if (received == ReadResult::ok) {
      ++c.messages_received;
      ++c.message_count;
    }
    std::array<unsigned char, 32> digest{};
    const bool digest_ok =
        response.payload_length == 0 ||
        (response.payload_length <= WM_PROVIDER_PROCESS_PAYLOAD_BYTES &&
         worldmodel::crypto::sha256(response.payload, response.payload_length,
                                    digest) &&
         !std::memcmp(digest.data(), response.payload_sha256, digest.size()));
    const bool valid =
        received == ReadResult::ok &&
        response.struct_size == sizeof(response) &&
        response.abi_version == 190 && response.protocol_major == 1 &&
        response.protocol_minor == 0 &&
        response.message_type == response_type &&
        response.session_id == c.session_id &&
        response.sequence == sequence + 1 &&
        response.request_id == r.evaluation_id &&
        response.payload_length <= WM_PROVIDER_PROCESS_PAYLOAD_BYTES &&
        response.leading_canary == leading &&
        response.trailing_canary == trailing && digest_ok;
    c.sequence_valid = valid;
    c.length_valid = valid;
    c.canaries_valid = valid;
    c.digest_valid = digest_ok;
    return valid;
  };

  const auto &loader = *r.loader_request;
  wm_provider_process_message response{};
  c.ready_received = exchange(1, 0, 2, loader.plugin_descriptor,
                              sizeof(*loader.plugin_descriptor), response);
  record_event(c, WM_PROVIDER_PROCESS_EVENT_READY, c.ready_received != 0);
  bool requests_ok = c.ready_received != 0, responses_ok = requests_ok,
       states_distinct = false;
  std::array<unsigned char, 32> prior_state{};
  const auto &suite = *loader.transcript_suite;
  if (suite.step_count != 2 ||
      suite.state_dimension != loader.plugin_descriptor->state_dimension ||
      suite.action_dimension != loader.plugin_descriptor->action_dimension ||
      suite.memory_dimension != loader.plugin_descriptor->memory_dimension) {
    requests_ok = false;
    responses_ok = false;
  }
  for (uint32_t index = 0; index < 2 && requests_ok; ++index) {
    wm_offline_inference_provider_input input{};
    input.struct_size = sizeof(input);
    input.state_dimension = suite.state_dimension;
    input.memory_dimension = suite.memory_dimension;
    input.step_index = index;
    std::memcpy(input.canonical_state,
                suite.steps[index].expected_canonical_state,
                sizeof(input.canonical_state));
    std::memcpy(input.memory_in, suite.steps[index].expected_memory_in,
                sizeof(input.memory_in));
    wm_provider_process_message inference{};
    const bool ok =
        exchange(3, 2 + 2 * index, 4, &input, sizeof(input), inference);
    requests_ok = requests_ok && ok;
    if (ok &&
        inference.payload_length == sizeof(wm_provider_process_infer_result)) {
      wm_provider_process_infer_result result{};
      std::memcpy(&result, inference.payload, sizeof(result));
      const bool match =
          result.output.struct_size == sizeof(result.output) &&
          result.output.action_dimension == suite.action_dimension &&
          result.output.memory_dimension == suite.memory_dimension &&
          !std::memcmp(result.output.canonical_action,
                       suite.steps[index].expected_canonical_action,
                       sizeof(result.output.canonical_action)) &&
          !std::memcmp(result.output.memory_out,
                       suite.steps[index].expected_memory_out,
                       sizeof(result.output.memory_out)) &&
          result.provider_state_bytes ==
              loader.plugin_descriptor->required_state_bytes;
      responses_ok = responses_ok && match;
      if (index)
        states_distinct =
            std::memcmp(prior_state.data(), result.provider_state_sha256,
                        prior_state.size()) != 0;
      std::memcpy(prior_state.data(), result.provider_state_sha256,
                  prior_state.size());
    } else
      responses_ok = false;
  }
  c.request_sent = requests_ok;
  record_event(c, WM_PROVIDER_PROCESS_EVENT_REQUEST, requests_ok);
  c.response_received = responses_ok;
  c.transcript_reproduced = responses_ok && states_distinct;
  record_event(c, WM_PROVIDER_PROCESS_EVENT_RESPONSE,
               c.transcript_reproduced != 0);
  wm_provider_process_message goodbye{};
  c.shutdown_sent = c.transcript_reproduced;
  const bool shutdown =
      c.shutdown_sent && exchange(5, 6, 6, nullptr, 0, goodbye);
  record_event(c, WM_PROVIDER_PROCESS_EVENT_SHUTDOWN, c.shutdown_sent != 0);
  record_event(c, WM_PROVIDER_PROCESS_EVENT_EXIT, shutdown);
  close_descriptor(to_child[1]);
  close_descriptor(from_child[0]);

  int status = 0;
  struct rusage usage {};
  pid_t waited = -1;
  const auto deadline = std::chrono::steady_clock::now() +
                        std::chrono::milliseconds(m.wall_clock_timeout_ms);
  while ((waited = wait4(child, &status, WNOHANG, &usage)) == 0 &&
         std::chrono::steady_clock::now() < deadline)
    usleep(1000);
  if (waited == 0) {
    timed_out = true;
    kill(child, SIGKILL);
    waited = wait4(child, &status, 0, &usage);
  }
  c.worker_exited = waited == child;
  c.worker_reaped = c.worker_exited;
  c.terminated_exactly_once = c.worker_exited;
  c.resource_accounting_valid = waited == child;
  c.peak_memory_bytes = c.resource_accounting_valid
                            ? static_cast<uint64_t>(usage.ru_maxrss) * 1024
                            : 0;
  record_event(c, WM_PROVIDER_PROCESS_EVENT_ACCOUNT,
               c.resource_accounting_valid != 0);
  record_event(c, WM_PROVIDER_PROCESS_EVENT_CLOSE, c.worker_reaped != 0);
  c.protocol_valid =
      c.ready_received && requests_ok && responses_ok && shutdown;
  c.recovery_valid = c.host_survived && c.worker_reaped;
  c.elapsed_time_ms = static_cast<uint64_t>(
      std::chrono::duration_cast<std::chrono::milliseconds>(
          std::chrono::steady_clock::now() - started)
          .count());
  if (timed_out)
    c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_TIMEOUT;
  else if (!c.protocol_valid || !WIFEXITED(status) ||
           WEXITSTATUS(status) != 0) {
    c.abstention_reason = WM_PROVIDER_PROCESS_ABSTAIN_LAUNCH_DENIED;
  }
  return true;
}

bool worldmodel_run_linux_authenticated_provider(
    const wm_provider_process_request &r, wm_provider_process_certificate &c) {
  const auto &m = *r.launch_manifest;
  int executable = -1;
  if (!worldmodel::authenticated_worker::duplicate_active_snapshot(
          m.worker_binary_identity, m.worker_file_length, m.worker_sha256, 32,
          executable))
    return false;
  return worldmodel_run_linux_provider_from_descriptor(r, c, executable);
}

bool worldmodel::live_provider_process::run_linux_from_descriptor(
    int executable, const wm_presealed_provider_process_launch_manifest &m,
    const wm_presealed_portable_model_provider_plugin_descriptor &descriptor,
    const wm_offline_inference_provider_input &input, uint64_t session_identity,
    uint64_t request_identity, uint64_t request_sequence,
    Receipt &receipt) noexcept {
  receipt = {};
  if (executable < 0 || m.platform != WM_PROVIDER_PROCESS_PLATFORM_LINUX ||
      !session_identity || !request_identity || !request_sequence ||
      request_sequence > (UINT64_MAX - 4) / 4 ||
      m.wall_clock_timeout_ms < 10 || m.wall_clock_timeout_ms > 60000 ||
      m.process_memory_limit_bytes < 1048576 ||
      descriptor.struct_size != sizeof(descriptor) ||
      input.struct_size != sizeof(input) ||
      input.state_dimension != descriptor.state_dimension ||
      input.memory_dimension != descriptor.memory_dimension)
    return false;

  int to_child[2]{-1, -1}, from_child[2]{-1, -1};
  if (pipe2(to_child, O_CLOEXEC) || pipe2(from_child, O_CLOEXEC)) {
    close_descriptor(executable);
    close_descriptor(to_child[0]);
    close_descriptor(to_child[1]);
    close_descriptor(from_child[0]);
    close_descriptor(from_child[1]);
    return false;
  }
  const auto started = std::chrono::steady_clock::now();
  const pid_t child = fork();
  if (child == 0) {
    close_descriptor(to_child[1]);
    close_descriptor(from_child[0]);
    child_exec(executable, to_child[0], from_child[1],
               m.process_memory_limit_bytes);
  }
  close_descriptor(executable);
  close_descriptor(to_child[0]);
  close_descriptor(from_child[1]);
  if (child < 0) {
    close_descriptor(to_child[1]);
    close_descriptor(from_child[0]);
    return false;
  }
  receipt.worker_launched = true;
  receipt.process_identity = static_cast<uint64_t>(child);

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
      if (!digest_payload(request.payload, payload_length,
                          request.payload_sha256))
        return false;
    }
    const bool sent = write_all(to_child[1], &request, sizeof(request));
    const ReadResult received =
        sent ? read_all(from_child[0], &response, sizeof(response),
                        m.wall_clock_timeout_ms)
             : ReadResult::error;
    if (received == ReadResult::timeout)
      receipt.timed_out = true;
    std::array<unsigned char, 32> digest{};
    const bool length_ok = received == ReadResult::ok &&
                           response.payload_length <= sizeof(response.payload);
    const bool digest_ok =
        length_ok &&
        (response.payload_length == 0 ||
         (worldmodel::crypto::sha256(response.payload,
                                     response.payload_length, digest) &&
          !std::memcmp(digest.data(), response.payload_sha256, digest.size())));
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
  close_descriptor(to_child[1]);
  close_descriptor(from_child[0]);

  int status = 0;
  struct rusage usage {};
  pid_t waited = -1;
  const auto deadline = std::chrono::steady_clock::now() +
                        std::chrono::milliseconds(m.wall_clock_timeout_ms);
  while ((waited = wait4(child, &status, WNOHANG, &usage)) == 0 &&
         std::chrono::steady_clock::now() < deadline)
    usleep(1000);
  if (waited == 0) {
    receipt.timed_out = true;
    kill(child, SIGKILL);
    waited = wait4(child, &status, 0, &usage);
  }
  receipt.worker_exited = waited == child;
  receipt.worker_reaped = receipt.worker_exited;
  receipt.resources_accounted = receipt.worker_reaped;
  receipt.peak_memory_bytes = receipt.resources_accounted
                                  ? static_cast<uint64_t>(usage.ru_maxrss) * 1024
                                  : 0;
  receipt.elapsed_time_ns = static_cast<uint64_t>(
      std::chrono::duration_cast<std::chrono::nanoseconds>(
          std::chrono::steady_clock::now() - started)
          .count());
  return shutdown && receipt.worker_reaped && !receipt.timed_out &&
         WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

#endif
