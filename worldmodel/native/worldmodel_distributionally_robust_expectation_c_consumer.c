#include "worldmodel_distributionally_robust_expectation.h"
int main(void) {
  wm_distributionally_robust_expectation_certificate certificate = {0};
  return WM_DISTRIBUTIONALLY_ROBUST_EXPECTATION_ABI_VERSION == 96U &&
                 WM_ROBUST_EXPECTATION_VALID == 1U && sizeof(certificate) > 0U
             ? 0
             : 1;
}
