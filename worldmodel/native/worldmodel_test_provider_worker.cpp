#include "worldmodel_portable_sha256.h"
#include "worldmodel_supervised_provider_restart_recovery.h"
#include <array>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <string>
#include <thread>
#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <fcntl.h>
#include <io.h>
#include <windows.h>
#else
#include <unistd.h>
#endif
namespace {
constexpr uint64_t LEADING = UINT64_C(0x190526A55AA55A01),
                   TRAILING = UINT64_C(0x1905265AA55AA502);
bool readm(wm_provider_process_message &m) {
  return std::fread(&m, 1, sizeof(m), stdin) == sizeof(m);
}
bool writem(const wm_provider_process_message &m) {
  return std::fwrite(&m, 1, sizeof(m), stdout) == sizeof(m) &&
         std::fflush(stdout) == 0;
}
bool sha(const unsigned char *p, size_t n, unsigned char out[32]) {
  std::array<unsigned char, 32> digest{};
  if (!worldmodel::crypto::sha256(p, n, digest))
    return false;
  std::memcpy(out, digest.data(), digest.size());
  return true;
}
uint64_t cid(const void *p, size_t n) {
  uint64_t h = UINT64_C(1469598103934665603);
  const auto *b = static_cast<const unsigned char *>(p);
  for (size_t i = 0; i < n; ++i) {
    h ^= b[i];
    h *= UINT64_C(1099511628211);
  }
  return h ? h : UINT64_C(1);
}
wm_provider_process_message base(const wm_provider_process_message &q,
                                 uint32_t type) {
  wm_provider_process_message z{};
  z.struct_size = sizeof(z);
  z.abi_version = 190;
  z.protocol_major = 1;
  z.message_type = type;
  z.session_id = q.session_id;
  z.sequence = q.sequence + 1;
  z.request_id = q.request_id;
  z.leading_canary = LEADING;
  z.trailing_canary = TRAILING;
  return z;
}
uint32_t
built_in_create(const wm_presealed_portable_model_provider_plugin_descriptor *,
                unsigned char *s, uint32_t cap, uint32_t *used) {
  if (!s || !used || cap < 64)
    return 2;
  std::memset(s, 0, 64);
  s[0] = 1;
  *used = 64;
  return 0;
}
uint32_t built_in_reset(unsigned char *s, uint32_t n) {
  if (!s || n != 64 || s[0] != 1)
    return 1;
  std::memset(s + 1, 0, 63);
  return 0;
}
uint32_t built_in_infer(unsigned char *s, uint32_t n,
                        const wm_offline_inference_provider_input *i,
                        wm_offline_inference_provider_output *o) {
  if (!s || n != 64 || s[0] != 1 || !i || !o)
    return 1;
  std::memset(o, 0, sizeof(*o));
  o->struct_size = sizeof(*o);
  o->action_dimension = 4;
  o->memory_dimension = 2;
  for (uint32_t k = 0; k < 4; ++k)
    o->canonical_action[k] =
        0.1 * i->canonical_state[k] + 0.01 * i->memory_in[0] + k;
  for (uint32_t k = 0; k < 2; ++k)
    o->memory_out[k] = i->memory_in[k] + 0.05 * i->canonical_state[k];
  ++s[1];
  return 0;
}
uint32_t built_in_destroy(unsigned char *s, uint32_t n) {
  if (!s || n != 64 || s[0] != 1)
    return 1;
  s[0] = 2;
  return 0;
}
const wm_portable_model_provider_plugin_function_table built_in_table = {
    sizeof(built_in_table),
    1,
    0,
    0,
    UINT64_C(52423),
    nullptr,
    built_in_create,
    built_in_reset,
    built_in_infer,
    built_in_destroy};
} // namespace
int main(int argc, char **argv) {
#if defined(_WIN32)
  if (_setmode(_fileno(stdin), _O_BINARY) == -1 ||
      _setmode(_fileno(stdout), _O_BINARY) == -1)
    return 90;
  std::string mode = argc > 1 ? argv[1] : "normal";
  if (argc <= 1) {
    const std::string stem = std::filesystem::path(argv[0]).stem().string();
    for (const char *x :
         {"terminal_checkpoint_fail", "postcommit_fail", "precommit_fail",
          "replay_fail", "shutdown_fail", "crash_step1", "restore_fail",
          "duplicate", "reorder", "crash", "hang", "malformed", "replay",
          "oversize", "canary", "resource"})
      if (stem.find(x) != std::string::npos) {
        mode = x;
        break;
      }
  }
#else
  std::string mode = argc > 1 ? argv[1] : "normal";
  if (argc <= 1) {
    const std::string stem = std::filesystem::path(argv[0]).stem().string();
    for (const char *x :
         {"terminal_checkpoint_fail", "postcommit_fail", "precommit_fail",
          "replay_fail", "shutdown_fail", "crash_step1", "restore_fail",
          "duplicate", "reorder", "crash", "hang", "malformed", "replay",
          "oversize", "canary", "resource"})
      if (stem.find(x) != std::string::npos) {
        mode = x;
        break;
      }
  }
  if (mode == "normal") {
    std::array<char, 1024> executable_path{};
    const ssize_t length =
        readlink("/proc/self/exe", executable_path.data(),
                 executable_path.size() - 1);
    if (length > 0) {
      executable_path[static_cast<size_t>(length)] = 0;
      const std::string stem =
          std::filesystem::path(executable_path.data()).stem().string();
      for (const char *x :
           {"terminal_checkpoint_fail", "postcommit_fail", "precommit_fail",
            "replay_fail", "shutdown_fail", "crash_step1", "restore_fail",
            "duplicate", "reorder", "crash", "hang", "malformed", "replay",
            "oversize", "canary", "resource"})
        if (stem.find(x) != std::string::npos) {
          mode = x;
          break;
        }
    }
  }
#endif
#if defined(_WIN32)
  if (mode == "resource") {
    void *pressure = VirtualAlloc(nullptr, SIZE_T(128) * 1024U * 1024U,
                                  MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!pressure)
      return 125;
    volatile unsigned char *pages =
        static_cast<volatile unsigned char *>(pressure);
    for (SIZE_T i = 0; i < SIZE_T(128) * 1024U * 1024U; i += 4096U)
      pages[i] = 1U;
    VirtualFree(pressure, 0, MEM_RELEASE);
    return 126;
  }
#else
  if (mode == "resource")
    return 125;
#endif
  const wm_portable_model_provider_plugin_function_table *table = nullptr;
  wm_presealed_portable_model_provider_plugin_descriptor descriptor{};
  std::array<unsigned char, WM_PROVIDER_PLUGIN_MAX_STATE_BYTES> state{};
  uint32_t used = 0, completed_steps = 0;
  uint64_t previous = 0;
  bool created = false, restored_once = false;
  wm_provider_process_message q{};
  while (readm(q)) {
    if (mode == "crash")
      std::abort();
    if (mode == "hang") {
      std::this_thread::sleep_for(std::chrono::minutes(10));
      return 91;
    }
    wm_provider_process_message z{};
    if (q.message_type == WM_PROVIDER_PROCESS_MESSAGE_HELLO) {
      if (q.payload_length != sizeof(descriptor))
        return 92;
      std::memcpy(&descriptor, q.payload, sizeof(descriptor));
      table = &built_in_table;
      if (table->function_table_identity !=
              descriptor.function_table_identity ||
          table->create(&descriptor, state.data(),
                        static_cast<uint32_t>(state.size()), &used) ||
          used != descriptor.required_state_bytes)
        return 94;
      created = true;
      z = base(q, WM_PROVIDER_PROCESS_MESSAGE_READY);
    } else if (q.message_type == WM_PROVIDER_PROCESS_MESSAGE_INFER) {
      if (!created ||
          q.payload_length != sizeof(wm_offline_inference_provider_input))
        return 94;
      if (mode == "precommit_fail" && completed_steps == 0)
        return 111;
      if (mode == "postcommit_fail" && completed_steps == 1)
        return 112;
      if (mode == "replay_fail" && restored_once)
        return 113;
      if (mode == "crash_step1" && completed_steps == 1)
        std::abort();
      wm_offline_inference_provider_input input{};
      std::memcpy(&input, q.payload, sizeof(input));
      wm_provider_process_infer_result result{};
      if (table->infer(state.data(), used, &input, &result.output))
        return 95;
      ++completed_steps;
      result.provider_state_bytes = used;
      if (!sha(state.data(), used, result.provider_state_sha256))
        return 96;
      z = base(q, WM_PROVIDER_PROCESS_MESSAGE_RESULT);
      z.payload_length = sizeof(result);
      std::memcpy(z.payload, &result, sizeof(result));
      z.payload_identity = cid(z.payload, z.payload_length);
      if (!sha(z.payload, z.payload_length, z.payload_sha256))
        return 97;
    } else if (q.message_type == WM_PROVIDER_RECOVERY_MESSAGE_CHECKPOINT) {
      if (mode == "terminal_checkpoint_fail" && completed_steps == 2)
        return 109;
      if (!created || used > WM_PROVIDER_RECOVERY_WIRE_STATE_BYTES)
        return 103;
      wm_provider_checkpoint_wire_payload checkpoint{};
      checkpoint.state_bytes = used;
      checkpoint.completed_step = completed_steps;
      std::memcpy(checkpoint.state, state.data(), used);
      if (!sha(checkpoint.state, used, checkpoint.state_sha256))
        return 104;
      z = base(q, WM_PROVIDER_RECOVERY_MESSAGE_CHECKPOINT_RESULT);
      z.payload_length = sizeof(checkpoint);
      std::memcpy(z.payload, &checkpoint, sizeof(checkpoint));
      if (!sha(z.payload, z.payload_length, z.payload_sha256))
        return 105;
    } else if (q.message_type == WM_PROVIDER_RECOVERY_MESSAGE_RESTORE) {
      if (mode == "restore_fail")
        return 108;
      if (!created ||
          q.payload_length != sizeof(wm_provider_checkpoint_wire_payload))
        return 106;
      wm_provider_checkpoint_wire_payload checkpoint{};
      std::memcpy(&checkpoint, q.payload, sizeof(checkpoint));
      unsigned char digest[32]{};
      if (!checkpoint.state_bytes || checkpoint.state_bytes != used ||
          checkpoint.state_bytes > WM_PROVIDER_RECOVERY_WIRE_STATE_BYTES ||
          !sha(checkpoint.state, checkpoint.state_bytes, digest) ||
          std::memcmp(digest, checkpoint.state_sha256, 32))
        return 107;
      std::memcpy(state.data(), checkpoint.state, checkpoint.state_bytes);
      completed_steps = checkpoint.completed_step;
      restored_once = true;
      z = base(q, WM_PROVIDER_RECOVERY_MESSAGE_RESTORE_RESULT);
    } else if (q.message_type == WM_PROVIDER_PROCESS_MESSAGE_SHUTDOWN) {
      if (mode == "shutdown_fail")
        return 110;
      if (!created || table->destroy(state.data(), used))
        return 98;
      created = false;
      table = nullptr;
      z = base(q, WM_PROVIDER_PROCESS_MESSAGE_BYE);
    } else
      return 100;
    if (mode == "malformed")
      ++z.abi_version;
    if (mode == "replay" && previous)
      z.sequence = previous;
    if (mode == "reorder")
      ++z.sequence;
    if (mode == "oversize")
      z.payload_length = WM_PROVIDER_PROCESS_PAYLOAD_BYTES + 1;
    if (mode == "canary")
      z.trailing_canary ^= 1;
    previous = z.sequence;
    if (mode == "duplicate" &&
        z.message_type == WM_PROVIDER_RECOVERY_MESSAGE_CHECKPOINT_RESULT &&
        !writem(z))
      return 101;
    if (!writem(z))
      return 101;
    if (z.message_type == WM_PROVIDER_PROCESS_MESSAGE_BYE)
      return 0;
  }
  return 102;
}
