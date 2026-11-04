#include "worldmodel_persistence_qualified_robust_action_context_join.h"
int main(void) {
  wm_persistence_qualified_robust_action_context_join_summary s = {0};
  return WM_PERSISTENCE_QUALIFIED_ROBUST_ACTION_CONTEXT_JOIN_ABI_VERSION == 147U &&
         WM_PERSISTENCE_ACTION_ABSTAIN_ACTION_UNAVAILABLE == 3U && sizeof(s) > 0U ? 0 : 1;
}
