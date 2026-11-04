#include <worldmodel_multicontact_grasp_trajectory_analysis.h>
int main(void) {
  wm_multicontact_grasp_trajectory_request q = {0};
  q.struct_size = (uint32_t)sizeof(q);
  q.abi_version = WM_MULTICONTACT_GRASP_TRAJECTORY_ABI_VERSION;
  return q.abi_version == UINT32_C(242) ? 0 : 1;
}
