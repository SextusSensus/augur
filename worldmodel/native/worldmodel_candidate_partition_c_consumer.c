#include "worldmodel_candidate_partition.h"
#include <stddef.h>
int main(void){wm_candidate_partition_certificate c={0};c.struct_size=(uint32_t)sizeof(c);return WM_CANDIDATE_PARTITION_ABI_VERSION==50U&&offsetof(wm_candidate_partition_certificate,rejected_ids)>0U?0:1;}
