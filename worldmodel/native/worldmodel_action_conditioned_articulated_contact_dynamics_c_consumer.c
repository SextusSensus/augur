#include "worldmodel_action_conditioned_articulated_contact_dynamics.h"
#include <stddef.h>
int main(void) {
  volatile uint32_t abi=WM_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION;
  wm_action_conditioned_articulated_contact_request q={0};
  wm_action_conditioned_articulated_contact_certificate c={0};
  wm_action_conditioned_articulated_contact_summary s={0};
  q.struct_size=(uint32_t)sizeof(q);c.struct_size=(uint32_t)sizeof(c);s.struct_size=(uint32_t)sizeof(s);
  return abi==268U && offsetof(wm_action_conditioned_articulated_contact_request,rigid_reduction_request)>0U ? 0 : 1;
}
