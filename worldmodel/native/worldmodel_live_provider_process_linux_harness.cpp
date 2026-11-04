#include "worldmodel_live_provider_process_internal.h"

#if defined(__linux__)
#include <cmath>
#include <fcntl.h>
#include <iostream>
#include <unistd.h>

namespace worldmodel::authenticated_worker {
bool duplicate_active_snapshot(uint64_t, uint64_t, const unsigned char *,
                               std::size_t, int &descriptor) noexcept {
  descriptor = -1;
  return false;
}
} // namespace worldmodel::authenticated_worker

int main(int argc, char **argv) {
  if (argc < 2 || argc > 3)
    return 2;
  const bool expect_failure = argc == 3;
  const int worker = open(argv[1], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
  if (worker < 0)
    return 3;
  wm_presealed_provider_process_launch_manifest manifest{};
  manifest.struct_size = sizeof(manifest);
  manifest.abi_version = WM_PROVIDER_PROCESS_ABI_VERSION;
  manifest.platform = WM_PROVIDER_PROCESS_PLATFORM_LINUX;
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
  input.step_index = 73;
  input.canonical_state[0] = 13.25;
  input.canonical_state[1] = -2.5;
  input.canonical_state[2] = 0.125;
  input.canonical_state[3] = 99.0;
  input.memory_in[0] = 0.75;
  input.memory_in[1] = -0.25;
  worldmodel::live_provider_process::Receipt receipt{};
  const bool ran = worldmodel::live_provider_process::run_linux_from_descriptor(
      worker, manifest, descriptor, input, UINT64_C(535001), UINT64_C(535002),
      UINT64_C(17), receipt);
  const auto &output = receipt.result.output;
  if (expect_failure) {
    const bool contained = !ran && receipt.worker_launched &&
                           receipt.worker_exited && receipt.worker_reaped;
    if (!contained) {
      std::cerr << "ran=" << ran << " launched=" << receipt.worker_launched
                << " exited=" << receipt.worker_exited
                << " reaped=" << receipt.worker_reaped
                << " timed_out=" << receipt.timed_out << '\n';
      return 5;
    }
    std::cout << "live malformed descriptor worker contained and reaped\n";
    return 0;
  }
  bool valid = ran && receipt.worker_launched && receipt.ready_received &&
               receipt.request_sent && receipt.response_received &&
               receipt.sequence_valid && receipt.length_valid &&
               receipt.digest_valid && receipt.canaries_valid &&
               receipt.shutdown_sent && receipt.worker_exited &&
               receipt.worker_reaped && receipt.resources_accounted &&
               !receipt.timed_out &&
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
    return 6;
  std::cout << "live unknown-input descriptor exchange passed\n";
  return 0;
}
#else
int main() { return 0; }
#endif
