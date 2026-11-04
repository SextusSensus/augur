#include "worldmodel_semantic_transition.h"
#include <stddef.h>
int main(void){wm_affine_transition_result r={0};r.struct_size=(uint32_t)sizeof(r);return WM_SEMANTIC_TRANSITION_ABI_VERSION==45U&&offsetof(wm_affine_transition_result,output)>0U?0:1;}
