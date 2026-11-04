#include "worldmodel_robust_typed_action_proposal.h"
int main(void) {
  wm_robust_typed_action_proposal_certificate c = {0};
  return WM_ROBUST_TYPED_ACTION_PROPOSAL_ABI_VERSION == 105U &&
         WM_MAX_ROBUST_ACTION_CHANNELS == 32U && sizeof(c) > 0U ? 0 : 1;
}
