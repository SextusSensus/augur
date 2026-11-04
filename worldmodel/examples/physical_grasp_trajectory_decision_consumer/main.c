#include <worldmodel_physical_grasp_trajectory_decision.h>
int main(void) {
  wm_physical_grasp_trajectory_decision_request q = {0};
  q.struct_size = (uint32_t)sizeof(q);
  q.abi_version = WM_PHYSICAL_GRASP_TRAJECTORY_DECISION_ABI_VERSION;
  return q.abi_version == UINT32_C(243) ? 0 : 1;
}
