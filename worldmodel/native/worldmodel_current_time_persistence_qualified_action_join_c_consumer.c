#include "worldmodel_current_time_persistence_qualified_action_join.h"
int main(void) {
  wm_current_time_persistence_qualified_action_join_summary s = {0};
  return WM_CURRENT_TIME_PERSISTENCE_QUALIFIED_ACTION_JOIN_ABI_VERSION == 148U &&
         WM_CURRENT_PERSISTENT_ABSTAIN_FRESHNESS_UNAVAILABLE == 4U && sizeof(s) > 0U ? 0 : 1;
}
