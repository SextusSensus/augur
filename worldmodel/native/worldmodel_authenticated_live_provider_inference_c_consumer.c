#include "worldmodel_authenticated_live_provider_inference.h"
#include <stddef.h>

int main(void) {
  wm_authenticated_live_provider_inference_request request = {0};
  wm_authenticated_live_provider_inference_certificate certificate = {0};
  wm_authenticated_live_provider_inference_summary summary = {0};
  (void)request;
  (void)certificate;
  (void)summary;
  return WM_AUTHENTICATED_LIVE_INFERENCE_ABI_VERSION == 198 &&
                 offsetof(wm_authenticated_live_provider_inference_request,
                          evidence_hash) % 8 == 0 &&
                 offsetof(wm_authenticated_live_provider_inference_certificate,
                          evidence_hash) % 8 == 0 &&
                 offsetof(wm_canonical_live_action_schema, evidence_hash) % 8 == 0
             ? 0
             : 1;
}
