#include "worldmodel_transition_grounded_minimax_proposal_join.h"
#include <stddef.h>
int main(void) {
  wm_transition_grounded_minimax_proposal_join_summary s = {0};
  return WM_TRANSITION_GROUNDED_MINIMAX_PROPOSAL_JOIN_ABI_VERSION == 154U &&
         offsetof(wm_transition_grounded_minimax_proposal_join_certificate,
                  winning_transition_hypothesis_identities) > 0U &&
         sizeof(s) > 0U ? 0 : 1;
}
