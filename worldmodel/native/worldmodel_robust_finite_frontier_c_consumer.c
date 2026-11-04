#include "worldmodel_robust_finite_frontier.h"
int main(void) {
  wm_robust_finite_frontier_certificate c = {0};
  return WM_ROBUST_FINITE_FRONTIER_ABI_VERSION == 101U &&
         WM_MAX_ROBUST_FRONTIER_CANDIDATES == 16U && sizeof(c) > 0U ? 0 : 1;
}
