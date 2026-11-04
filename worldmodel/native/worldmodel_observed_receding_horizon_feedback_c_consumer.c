#include "worldmodel_observed_receding_horizon_feedback.h"
int main(void) {
  wm_observed_receding_horizon_feedback_request request = {0};
  wm_observed_receding_horizon_feedback_certificate certificate = {0};
  wm_observed_receding_horizon_feedback_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_OBSERVED_RECEDING_HORIZON_FEEDBACK_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(230) && certificate.struct_size &&
                 summary.struct_size
             ? 0
             : 1;
}

