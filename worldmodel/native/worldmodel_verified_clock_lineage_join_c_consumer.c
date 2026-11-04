#include "worldmodel_verified_clock_lineage_join.h"
int main(void) {
  wm_verified_clock_lineage_join_certificate c = {0};
  return WM_VERIFIED_CLOCK_LINEAGE_JOIN_ABI_VERSION == 109U &&
         WM_CLOCK_LINEAGE_JOIN_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
