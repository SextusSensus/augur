#include "worldmodel_live_split_bound_reduction_lookahead.h"

int main(void) {
  wm_live_split_bound_reduction_lookahead_request request = {0};
  wm_live_split_bound_reduction_lookahead_certificate certificate = {0};
  wm_live_split_bound_reduction_lookahead_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_LIVE_SPLIT_BOUND_REDUCTION_LOOKAHEAD_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(222) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
