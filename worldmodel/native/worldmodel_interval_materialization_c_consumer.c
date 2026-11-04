#include "worldmodel_interval_materialization.h"
#include <stddef.h>
int main(void){wm_interval_state_receipt r={0};r.struct_size=(uint32_t)sizeof(r);return WM_INTERVAL_MATERIALIZATION_ABI_VERSION==47U&&WM_INTERVAL_ACCUMULATION_ALGORITHM==1U&&offsetof(wm_interval_state_receipt,coordinates)>0U?0:1;}
