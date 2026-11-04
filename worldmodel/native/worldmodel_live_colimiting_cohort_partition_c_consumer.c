#include "worldmodel_live_colimiting_cohort_partition.h"

int main(void) {
  wm_live_colimiting_cohort_partition_request request = {0};
  wm_live_colimiting_cohort_partition_certificate certificate = {0};
  wm_live_colimiting_cohort_partition_summary summary = {0};
  request.struct_size = (uint32_t)sizeof(request);
  request.abi_version = WM_LIVE_COLIMITING_COHORT_PARTITION_ABI_VERSION;
  certificate.struct_size = (uint32_t)sizeof(certificate);
  summary.struct_size = (uint32_t)sizeof(summary);
  return request.abi_version == UINT32_C(221) &&
                 certificate.struct_size != UINT32_C(0) &&
                 summary.struct_size != UINT32_C(0)
             ? 0
             : 1;
}
