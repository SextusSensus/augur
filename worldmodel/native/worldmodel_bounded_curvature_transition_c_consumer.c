#include "worldmodel_bounded_curvature_transition.h"
#include <stddef.h>
int main(void){wm_bounded_curvature_input k={0};k.struct_size=(uint32_t)sizeof(k);return WM_BOUNDED_CURVATURE_TRANSITION_ABI_VERSION==46U&&offsetof(wm_bounded_curvature_input,radius_m_s3)>0U?0:1;}
