#include "worldmodel_adaptive_partition_refinement.h"
#include <stddef.h>
int main(void){wm_partition_refinement_proposal p={0};p.struct_size=(uint32_t)sizeof(p);return WM_ADAPTIVE_PARTITION_REFINEMENT_ABI_VERSION==37U&&offsetof(wm_partition_refinement_proposal,split_s)>0U?0:1;}
