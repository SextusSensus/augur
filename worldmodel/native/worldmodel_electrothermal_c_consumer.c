#include "worldmodel_electrothermal.h"
#include <stdio.h>
int main(void){printf("%u %zu %zu %zu %zu %zu %zu\n",WM_ELECTROTHERMAL_ABI_VERSION,sizeof(wm_electrothermal_model),sizeof(wm_electrical_bus_bound),sizeof(wm_electrothermal_input),sizeof(wm_electrothermal_state),sizeof(wm_electrothermal_result),sizeof(wm_electrothermal_summary));return WM_ELECTROTHERMAL_ABI_VERSION==11?0:1;}
