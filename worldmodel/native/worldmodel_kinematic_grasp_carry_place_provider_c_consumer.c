#include "worldmodel_kinematic_grasp_carry_place_provider.h"
#include <stddef.h>
_Static_assert(WM_KINEMATIC_GRASP_CARRY_PLACE_PROVIDER_ABI_VERSION == 235,
               "ABI version");
_Static_assert(offsetof(wm_kinematic_grasp_carry_place_provider_certificate,
                        provider_result) >
                   offsetof(wm_kinematic_grasp_carry_place_provider_certificate,
                            input_content_identity), "provider result order");
int main(void) {
  wm_kinematic_grasp_carry_place_provider_request r = {0};
  wm_kinematic_grasp_carry_place_provider_certificate c = {0};
  wm_kinematic_grasp_carry_place_provider_summary s = {0};
  (void)r; (void)c; (void)s; return 0;
}
