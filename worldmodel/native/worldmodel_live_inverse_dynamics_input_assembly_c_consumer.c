#include "worldmodel_live_inverse_dynamics_input_assembly.h"
#include <stddef.h>
_Static_assert(WM_LIVE_INVERSE_DYNAMICS_INPUT_ASSEMBLY_ABI_VERSION==208,"ABI");
_Static_assert(offsetof(wm_live_inverse_dynamics_input_certificate,states)>offsetof(wm_live_inverse_dynamics_input_certificate,config),"layout");
int main(void){wm_live_inverse_dynamics_input_assembly_request q={0};wm_live_inverse_dynamics_input_certificate c={0};return sizeof(q)&&sizeof(c)?0:1;}
