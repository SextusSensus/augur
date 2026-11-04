#include "worldmodel_split_conformal_dynamics_residual.h"
int main(void) {
  wm_split_conformal_dynamics_residual_summary s = {0};
  return WM_SPLIT_CONFORMAL_DYNAMICS_RESIDUAL_ABI_VERSION == 132U &&
         sizeof(s) > 0U ? 0 : 1;
}
