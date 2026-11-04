#include "worldmodel_polyhedral_force_closure.h"

int main(void) {
  wm_polyhedral_force_closure_request request = {0};
  wm_polyhedral_force_closure_certificate certificate = {0};
  wm_polyhedral_force_closure_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_POLYHEDRAL_FORCE_CLOSURE_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(238) && certificate.struct_size &&
                 summary.struct_size ? 0 : 1;
}
