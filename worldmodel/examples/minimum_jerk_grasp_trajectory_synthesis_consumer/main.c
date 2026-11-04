#include <worldmodel_minimum_jerk_grasp_trajectory_synthesis.h>
int main(void) {
  wm_minimum_jerk_grasp_synthesis_request q = {0};
  q.struct_size = (uint32_t)sizeof(q);
  q.abi_version = WM_MINIMUM_JERK_GRASP_SYNTHESIS_ABI_VERSION;
  return q.abi_version == UINT32_C(244) ? 0 : 1;
}
