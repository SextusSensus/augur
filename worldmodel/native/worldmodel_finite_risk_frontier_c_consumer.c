#include "worldmodel_finite_risk_frontier.h"
int main(void) {
  wm_finite_risk_frontier_certificate certificate = {0};
  return WM_FINITE_RISK_FRONTIER_ABI_VERSION == 94U &&
                 WM_MAX_RISK_FRONTIER_CANDIDATES == 16U && sizeof(certificate) > 0U
             ? 0
             : 1;
}
