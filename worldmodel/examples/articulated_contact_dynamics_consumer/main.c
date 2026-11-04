#include "worldmodel_action_conditioned_articulated_contact_dynamics.h"
int main(void){
  wm_action_conditioned_articulated_contact_request q={0};
  wm_action_conditioned_articulated_contact_certificate c={0};
  wm_action_conditioned_articulated_contact_summary s={0};
  q.struct_size=(uint32_t)sizeof(q);q.abi_version=WM_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION;
  return wm_step_action_conditioned_articulated_contact_dynamics(&q,&c,&s)==UINT32_C(1)?0:1;
}
