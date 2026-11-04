#ifndef WORLDMODEL_AUTHENTICATED_WORKER_HANDLE_INTERNAL_H
#define WORLDMODEL_AUTHENTICATED_WORKER_HANDLE_INTERNAL_H

#include <cstddef>
#include <cstdint>

struct wm_authenticated_provider_bundle_binding;

namespace worldmodel::authenticated_worker {

// Returns a close-on-exec duplicate of the active, authenticated worker snapshot.
// The caller owns the returned descriptor. This is intentionally internal: public
// callers must enter through the authenticated activation ABI.
bool duplicate_active_snapshot(uint64_t bundle_identity,
                               uint64_t expected_length,
                               const unsigned char* expected_sha256,
                               std::size_t sha256_length,
                               int& descriptor) noexcept;

bool matches_active_binding(
    const wm_authenticated_provider_bundle_binding &binding) noexcept;
bool finalize_active_snapshot(uint64_t activation_token,
                              uint64_t bundle_identity,
                              uint64_t expected_length,
                              const unsigned char *expected_sha256,
                              std::size_t sha256_length,
                              bool &unchanged) noexcept;

}  // namespace worldmodel::authenticated_worker

#endif
