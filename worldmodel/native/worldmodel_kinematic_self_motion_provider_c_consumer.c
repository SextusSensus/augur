#include "worldmodel_kinematic_self_motion_provider.h"

int main(void) {
  wm_kinematic_self_motion_provider_request request = {0};
  wm_kinematic_self_motion_provider_certificate certificate = {0};
  wm_kinematic_self_motion_provider_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_KINEMATIC_SELF_MOTION_PROVIDER_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(232) && certificate.struct_size &&
                 summary.struct_size
             ? 0
             : 1;
}
