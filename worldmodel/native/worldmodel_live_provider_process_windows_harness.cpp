#include "worldmodel_live_provider_process_internal.h"

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <cmath>
#include <filesystem>
#include <iostream>
#include <string>

int main(int argc, char **argv) {
  if (argc < 2 || argc > 3)
    return 2;
  const bool expect_failure = argc == 3;
  std::error_code ec;
  const auto worker =
      std::filesystem::weakly_canonical(std::filesystem::path(argv[1]), ec);
  if (ec || !worker.is_absolute())
    return 3;
  HANDLE retained = CreateFileA(worker.string().c_str(), GENERIC_READ,
                                FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                                FILE_ATTRIBUTE_NORMAL, nullptr);
  if (retained == INVALID_HANDLE_VALUE)
    return 4;

  wm_presealed_provider_process_launch_manifest manifest{};
  manifest.struct_size = sizeof(manifest);
  manifest.abi_version = WM_PROVIDER_PROCESS_ABI_VERSION;
  manifest.platform = WM_PROVIDER_PROCESS_PLATFORM_WINDOWS;
  manifest.wall_clock_timeout_ms = expect_failure ? 200 : 5000;
  manifest.process_memory_limit_bytes = UINT64_C(268435456);
  wm_presealed_portable_model_provider_plugin_descriptor descriptor{};
  descriptor.struct_size = sizeof(descriptor);
  descriptor.abi_version = WM_PROVIDER_PLUGIN_CONFORMANCE_ABI_VERSION;
  descriptor.function_table_identity = UINT64_C(52423);
  descriptor.required_state_bytes = 64;
  descriptor.state_dimension = 4;
  descriptor.action_dimension = 4;
  descriptor.memory_dimension = 2;
  wm_offline_inference_provider_input input{};
  input.struct_size = sizeof(input);
  input.state_dimension = 4;
  input.memory_dimension = 2;
  input.step_index = 91;
  input.canonical_state[0] = -37.125;
  input.canonical_state[1] = 4.75;
  input.canonical_state[2] = 0.03125;
  input.canonical_state[3] = 123.5;
  input.memory_in[0] = -0.625;
  input.memory_in[1] = 0.875;
  worldmodel::live_provider_process::Receipt receipt{};
  const bool ran = worldmodel::live_provider_process::run_windows_locked_path(
      worker.string().c_str(), manifest, descriptor, input, UINT64_C(535101),
      UINT64_C(535102), UINT64_C(19), receipt);
  const bool lock_held = DeleteFileA(worker.string().c_str()) == 0 &&
                         GetLastError() == ERROR_SHARING_VIOLATION;
  CloseHandle(retained);

  const auto &output = receipt.result.output;
  if (expect_failure) {
    const bool contained = !ran && lock_held && receipt.worker_launched &&
                           receipt.worker_exited && receipt.worker_reaped;
    if (!contained)
      return 6;
    std::cout << "live malformed worker contained and reaped\n";
    return 0;
  }
  bool valid = ran && lock_held && receipt.worker_launched &&
               receipt.ready_received && receipt.request_sent &&
               receipt.response_received && receipt.sequence_valid &&
               receipt.length_valid && receipt.digest_valid &&
               receipt.canaries_valid && receipt.shutdown_sent &&
               receipt.worker_exited && receipt.worker_reaped &&
               receipt.resources_accounted && !receipt.timed_out &&
               output.struct_size == sizeof(output) &&
               output.action_dimension == 4 && output.memory_dimension == 2 &&
               receipt.result.provider_state_bytes == 64;
  for (uint32_t i = 0; i < 4; ++i)
    valid = valid &&
            std::fabs(output.canonical_action[i] -
                      (0.1 * input.canonical_state[i] +
                       0.01 * input.memory_in[0] + i)) < 1e-12;
  for (uint32_t i = 0; i < 2; ++i)
    valid = valid &&
            std::fabs(output.memory_out[i] -
                      (input.memory_in[i] + 0.05 * input.canonical_state[i])) <
                1e-12;
  for (uint32_t i = 4; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i)
    valid = valid && output.canonical_action[i] == 0;
  for (uint32_t i = 2; i < WM_OFFLINE_INFERENCE_MAX_VALUES; ++i)
    valid = valid && output.memory_out[i] == 0;
  if (!valid)
    return 5;
  std::cout << "live unknown-input locked-path exchange passed\n";
  return 0;
}
#else
int main() { return 0; }
#endif
