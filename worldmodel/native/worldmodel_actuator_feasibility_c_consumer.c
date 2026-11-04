#include "worldmodel_actuator_feasibility.h"
#include <stdio.h>
int main(void){printf("%u %zu %zu %zu %zu %zu %zu\n",WM_ACTUATOR_FEASIBILITY_ABI_VERSION,sizeof(wm_actuator_model),sizeof(wm_actuator_request),sizeof(wm_actuator_observation),sizeof(wm_actuator_exposure_state),sizeof(wm_actuator_result),sizeof(wm_actuator_summary));return WM_ACTUATOR_FEASIBILITY_ABI_VERSION==10?0:1;}
