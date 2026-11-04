#include "worldmodel_live_embodiment_action_materialization.h"
#include <stddef.h>
int main(void) {
  wm_live_embodiment_action_certificate c = {0};
  (void)c;
  return WM_LIVE_EMBODIMENT_ACTION_ABI_VERSION == 199 &&
                 offsetof(wm_live_embodiment_action_certificate, evidence_hash) %
                         8 ==
                     0
             ? 0
             : 1;
}
