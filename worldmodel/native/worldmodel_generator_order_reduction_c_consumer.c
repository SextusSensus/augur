#include "worldmodel_generator_order_reduction.h"
#include <stddef.h>
int main(void){
 wm_extended_joint_residual_set x={0};
 wm_generator_order_reduction_request r={0};
 wm_generator_order_reduction_certificate c={0};
 x.struct_size=(uint32_t)sizeof(x);r.struct_size=(uint32_t)sizeof(r);c.struct_size=(uint32_t)sizeof(c);
 return (WM_GENERATOR_ORDER_REDUCTION_ABI_VERSION==34U&&WM_MAX_EXTENDED_JOINT_GENERATORS==8U&&offsetof(wm_generator_reduction_result,output)>0U)?0:1;
}
