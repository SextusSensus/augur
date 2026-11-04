#include "worldmodel_continuous_actuator_derating.h"
#include <stddef.h>
int main(void){wm_continuous_actuator_derating_certificate c={0};return WM_CONTINUOUS_ACTUATOR_DERATING_ABI_VERSION==60U&&offsetof(wm_continuous_actuator_derating_certificate,dynamics)>0U&&sizeof(c.actuator_ids)/sizeof(c.actuator_ids[0])==WM_MAX_ACTION_INTENT_AXES?0:1;}
