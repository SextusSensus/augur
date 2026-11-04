#include "worldmodel_robust_proposal_freshness.h"
int main(void) {
  wm_robust_proposal_freshness_certificate c = {0};
  return WM_ROBUST_PROPOSAL_FRESHNESS_ABI_VERSION == 103U &&
         WM_ROBUST_FRESHNESS_TIME_UNIT_TICK == 1U && sizeof(c) > 0U ? 0 : 1;
}
