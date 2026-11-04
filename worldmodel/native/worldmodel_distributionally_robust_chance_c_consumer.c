#include "worldmodel_distributionally_robust_chance.h"
int main(void) {
  wm_distributionally_robust_chance_certificate certificate = {0};
  return WM_DISTRIBUTIONALLY_ROBUST_CHANCE_ABI_VERSION == 97U &&
                 WM_ROBUST_CHANCE_VALID == 1U && sizeof(certificate) > 0U
             ? 0
             : 1;
}
