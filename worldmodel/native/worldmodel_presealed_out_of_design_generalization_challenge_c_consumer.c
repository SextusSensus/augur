#include "worldmodel_presealed_out_of_design_generalization_challenge.h"
#include <stddef.h>
int main(void) {
  wm_presealed_held_out_challenge_manifest manifest = {0};
  wm_presealed_out_of_design_generalization_challenge_request request = {0};
  wm_presealed_out_of_design_generalization_challenge_certificate certificate = {0};
  wm_presealed_out_of_design_generalization_challenge_summary summary = {0};
  (void)manifest; (void)request; (void)certificate; (void)summary;
  return WM_PRESEALED_OUT_OF_DESIGN_GENERALIZATION_CHALLENGE_ABI_VERSION == 166 &&
         WM_HELD_OUT_NOVELTY_MASK == 7 &&
         offsetof(wm_presealed_held_out_challenge_endpoint, endpoint_id) % 8 == 0 ? 0 : 1;
}
