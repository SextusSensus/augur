#include "worldmodel_live_depth_three_plateau_escape.h"

int main(void) {
  wm_live_depth_three_plateau_escape_request request = {0};
  wm_live_depth_three_plateau_escape_certificate certificate = {0};
  wm_live_depth_three_plateau_escape_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_LIVE_DEPTH_THREE_PLATEAU_ESCAPE_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(225) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
