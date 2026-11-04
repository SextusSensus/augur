#include "worldmodel_floating_base_articulated_contact_dynamics.h"
#include <stddef.h>
int main(void){volatile uint32_t abi=WM_FLOATING_ARTICULATED_CONTACT_DYNAMICS_ABI_VERSION;wm_floating_base_articulated_contact_request q={0};wm_floating_base_articulated_contact_certificate c={0};wm_floating_base_articulated_contact_summary s={0};q.struct_size=(uint32_t)sizeof(q);c.struct_size=(uint32_t)sizeof(c);s.struct_size=(uint32_t)sizeof(s);return abi==269U&&offsetof(wm_floating_base_articulated_contact_certificate,generalized_mass_matrix)>0U?0:1;}
