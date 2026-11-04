#include "worldmodel_live_proposal_state_revalidation.h"
#include <stddef.h>
int main(void) {
  wm_live_proposal_state_revalidation_certificate certificate = {0};
  (void)certificate;
  return WM_LIVE_PROPOSAL_STATE_REVALIDATION_ABI_VERSION == 200 &&
                 offsetof(wm_live_proposal_state_revalidation_certificate,
                          evidence_hash) % 8 == 0
             ? 0
             : 1;
}
