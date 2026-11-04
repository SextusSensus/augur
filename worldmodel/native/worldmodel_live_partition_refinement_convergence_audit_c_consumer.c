#include "worldmodel_live_partition_refinement_convergence_audit.h"

int main(void) {
  wm_live_partition_refinement_convergence_request request = {0};
  wm_live_partition_refinement_convergence_certificate certificate = {0};
  wm_live_partition_refinement_convergence_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_LIVE_PARTITION_REFINEMENT_CONVERGENCE_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(219) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
