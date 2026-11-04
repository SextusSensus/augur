#include "worldmodel_live_action_state_semantic_binding.h"
#include <stddef.h>
_Static_assert(WM_LIVE_ACTION_STATE_SEMANTIC_BINDING_ABI_VERSION==202,"ABI");
_Static_assert(offsetof(wm_live_action_state_relation,target_nominal)>offsetof(wm_live_action_state_relation,entity_id),"relation layout");
int main(void){wm_live_action_state_semantic_binding_request q={0};wm_live_action_state_semantic_binding_certificate c={0};wm_live_action_state_semantic_binding_summary s={0};return sizeof(q)&&sizeof(c)&&sizeof(s)?0:1;}
