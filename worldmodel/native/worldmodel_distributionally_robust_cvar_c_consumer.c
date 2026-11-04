#include "worldmodel_distributionally_robust_cvar.h"
int main(void) {
  wm_distributionally_robust_cvar_certificate certificate = {0};
  return WM_DISTRIBUTIONALLY_ROBUST_CVAR_ABI_VERSION == 98U &&
                 WM_ROBUST_CVAR_VALID == 1U && sizeof(certificate) > 0U
             ? 0
             : 1;
}
