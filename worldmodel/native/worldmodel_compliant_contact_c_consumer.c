#include "worldmodel_compliant_contact.h"
_Static_assert(WM_COMPLIANT_CONTACT_ABI_VERSION==18U,"unexpected compliant-contact ABI");
int main(void){
 (void)&wm_step_compliant_contacts;
 (void)&wm_initialize_compliant_states_from_coupled_impact;
 (void)&wm_derive_contact_mode_observations_from_compliant_results;
 (void)&wm_derive_contact_wrenches_from_compliant_results;
 return 0;
}
