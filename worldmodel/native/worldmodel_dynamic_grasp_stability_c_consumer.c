#include "worldmodel_dynamic_grasp_stability.h"
int main(void){wm_dynamic_grasp_stability_request q={0};q.struct_size=(uint32_t)sizeof(q);q.abi_version=WM_DYNAMIC_GRASP_STABILITY_ABI_VERSION;return q.abi_version==UINT32_C(240)?0:1;}
