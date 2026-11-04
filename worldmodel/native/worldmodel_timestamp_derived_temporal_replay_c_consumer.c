#include "worldmodel_timestamp_derived_temporal_replay.h"
int main(void) {
  wm_timestamp_derived_temporal_replay_certificate c = {0};
  wm_timestamped_previous_command_state p = {0};
  return WM_TIMESTAMP_DERIVED_TEMPORAL_REPLAY_ABI_VERSION == 110U &&
         WM_TIMESTAMP_REPLAY_ABSTAINED == 2U && sizeof(c) > sizeof(p) ? 0 : 1;
}
