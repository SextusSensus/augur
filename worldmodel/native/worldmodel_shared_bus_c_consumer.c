#include "worldmodel_shared_bus.h"
#include <stdio.h>
int main(void){printf("%u %zu %zu %zu %zu %zu\n",WM_SHARED_BUS_ABI_VERSION,sizeof(wm_source_model),sizeof(wm_source_request),sizeof(wm_source_state),sizeof(wm_bus_result),sizeof(wm_bus_summary));return WM_SHARED_BUS_ABI_VERSION==13?0:1;}
