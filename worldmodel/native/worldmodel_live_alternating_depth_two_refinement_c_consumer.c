#include "worldmodel_live_alternating_depth_two_refinement.h"

int main(void) {
  wm_live_alternating_depth_two_refinement_request request = {0};
  wm_live_alternating_depth_two_refinement_certificate certificate = {0};
  wm_live_alternating_depth_two_refinement_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_LIVE_ALTERNATING_DEPTH_TWO_REFINEMENT_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(224) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
