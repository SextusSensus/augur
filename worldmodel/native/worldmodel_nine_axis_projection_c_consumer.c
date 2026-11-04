#include "worldmodel_nine_axis_projection.h"
#include <stddef.h>
int main(void){wm_semantic_joint_residual_set s={0};s.struct_size=(uint32_t)sizeof(s);return WM_NINE_AXIS_PROJECTION_ABI_VERSION==43U&&WM_MAX_SEMANTIC_GENERATORS==9U&&offsetof(wm_semantic_joint_residual_set,generator_ids)>0U?0:1;}
