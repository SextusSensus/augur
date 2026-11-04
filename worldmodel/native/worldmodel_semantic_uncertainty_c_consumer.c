#include "worldmodel_semantic_uncertainty.h"
#include <stddef.h>
int main(void){wm_affine_uncertainty_state s={0};s.struct_size=(uint32_t)sizeof(s);return WM_SEMANTIC_UNCERTAINTY_ABI_VERSION==44U&&WM_MAX_AFFINE_DIMENSION==6U&&WM_MAX_AFFINE_AXES==16U&&offsetof(wm_affine_uncertainty_state,axis_values)>0U?0:1;}
