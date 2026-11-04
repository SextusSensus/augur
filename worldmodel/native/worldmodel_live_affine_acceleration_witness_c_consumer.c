#include "worldmodel_live_affine_acceleration_witness.h"
#include <stddef.h>
_Static_assert(WM_LIVE_AFFINE_ACCELERATION_WITNESS_ABI_VERSION==207,"ABI");
_Static_assert(offsetof(wm_live_affine_acceleration_channel_witness,bias)>offsetof(wm_live_affine_acceleration_channel_witness,target_value),"layout");
int main(void){wm_live_affine_acceleration_witness_request q={0};wm_live_affine_acceleration_witness_certificate c={0};return sizeof(q)&&sizeof(c)?0:1;}
