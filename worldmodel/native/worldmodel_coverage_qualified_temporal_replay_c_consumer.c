#include "worldmodel_coverage_qualified_temporal_replay.h"
int main(void) {
  wm_coverage_qualified_temporal_replay_summary s = {0};
  return WM_COVERAGE_QUALIFIED_TEMPORAL_REPLAY_ABI_VERSION == 124U &&
         WM_COVERAGE_TEMPORAL_REPLAY_ABSTAINED == 2U && sizeof(s) > 0U ? 0 : 1;
}
