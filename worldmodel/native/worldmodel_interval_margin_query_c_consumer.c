#include "worldmodel_interval_margin_query.h"
#include <stddef.h>
int main(void){wm_interval_margin_result r={0};r.struct_size=(uint32_t)sizeof(r);return WM_INTERVAL_MARGIN_QUERY_ABI_VERSION==48U&&WM_MARGIN_NO_QUERY==4U&&offsetof(wm_interval_margin_result,lower)>0U?0:1;}
