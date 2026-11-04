#include "worldmodel_out_of_process_provider_containment.h"
#include <stddef.h>
#include <stdint.h>

_Static_assert(WM_PROVIDER_PROCESS_ABI_VERSION == UINT32_C(190), "ABI version");
_Static_assert(WM_PROVIDER_PROCESS_MAX_EVENTS == UINT32_C(8), "event capacity");
_Static_assert(WM_PROVIDER_PROCESS_MAX_MESSAGES == UINT32_C(8), "message capacity");
_Static_assert(WM_PROVIDER_PROCESS_PAYLOAD_BYTES == UINT32_C(256), "payload capacity");
_Static_assert(offsetof(wm_provider_process_message, payload) >
               offsetof(wm_provider_process_message, payload_sha256), "message layout");
_Static_assert(offsetof(wm_presealed_provider_process_launch_manifest,
                        canonical_bundle_root) >
               offsetof(wm_presealed_provider_process_launch_manifest,
                        worker_sha256), "manifest layout");
_Static_assert(offsetof(wm_provider_process_certificate, events) >
               offsetof(wm_provider_process_certificate, after_sha256),
               "certificate layout");

int main(void) {
 wm_provider_process_certificate certificate = {0};
 (void)certificate;
 return offsetof(wm_provider_process_certificate, evaluation_evidence_hash) % 8U == 0U
            ? 0
            : 1;
}
