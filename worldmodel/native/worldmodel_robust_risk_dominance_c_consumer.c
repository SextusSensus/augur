#include "worldmodel_robust_risk_dominance.h"
int main(void) {
  wm_robust_risk_dominance_certificate certificate = {0};
  return WM_ROBUST_RISK_DOMINANCE_ABI_VERSION == 100U &&
         WM_ROBUST_RISK_INDETERMINATE == 3U && sizeof(certificate) > 0U ? 0 : 1;
}
