#ifndef WORLDMODEL_LIVE_PROVIDER_PROCESS_INTERNAL_H
#define WORLDMODEL_LIVE_PROVIDER_PROCESS_INTERNAL_H

#include "worldmodel_out_of_process_provider_containment.h"

namespace worldmodel::live_provider_process {

struct Receipt {
  bool worker_launched = false;
  bool ready_received = false;
  bool request_sent = false;
  bool response_received = false;
  bool sequence_valid = false;
  bool length_valid = false;
  bool digest_valid = false;
  bool canaries_valid = false;
  bool shutdown_sent = false;
  bool worker_exited = false;
  bool worker_reaped = false;
  bool resources_accounted = false;
  bool timed_out = false;
  uint64_t process_identity = 0;
  uint64_t elapsed_time_ns = 0;
  uint64_t peak_memory_bytes = 0;
  wm_provider_process_infer_result result{};
};

#if defined(__linux__)
bool run_linux_from_descriptor(
    int executable_descriptor,
    const wm_presealed_provider_process_launch_manifest &manifest,
    const wm_presealed_portable_model_provider_plugin_descriptor &descriptor,
    const wm_offline_inference_provider_input &input, uint64_t session_identity,
    uint64_t request_identity, uint64_t request_sequence,
    Receipt &receipt) noexcept;
#endif
#if defined(_WIN32)
bool run_windows_locked_path(
    const char *canonical_locked_worker_path,
    const wm_presealed_provider_process_launch_manifest &manifest,
    const wm_presealed_portable_model_provider_plugin_descriptor &descriptor,
    const wm_offline_inference_provider_input &input, uint64_t session_identity,
    uint64_t request_identity, uint64_t request_sequence,
    Receipt &receipt) noexcept;
#endif

} // namespace worldmodel::live_provider_process

#endif
