#include "worldmodel_structured_observation_world_state_ingress.h"
#include <stddef.h>

int main(void) {
  wm_structured_observation_ingress_certificate certificate = {0};
  (void)certificate;
  return WM_STRUCTURED_OBSERVATION_INGRESS_ABI_VERSION == 196 &&
                 WM_MAX_OBSERVATION_SOURCES == 16 &&
                 WM_WORLD_STATE_CHANNEL_CONFLICTING == 4 &&
                 offsetof(wm_structured_observation_ingress_certificate,
                          snapshot) % 8 == 0
             ? 0
             : 1;
}
