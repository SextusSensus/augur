#include "worldmodel_unique_robust_proposal.h"
int main(void) {
  wm_unique_robust_proposal_certificate c = {0};
  return WM_UNIQUE_ROBUST_PROPOSAL_ABI_VERSION == 102U &&
         WM_UNIQUE_ROBUST_ABSTAINED == 2U && sizeof(c) > 0U ? 0 : 1;
}
