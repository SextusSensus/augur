#include "worldmodel_conformal_uncertainty_join.h"
int main(void) {
  wm_conformal_uncertainty_join_certificate c = {0};
  return WM_CONFORMAL_UNCERTAINTY_JOIN_ABI_VERSION == 117U &&
         WM_CONFORMAL_JOIN_ABSTAINED == 4U && sizeof(c) > 0U ? 0 : 1;
}
