#include "worldmodel_provider_capability_routing.h"
#include <stddef.h>
_Static_assert(WM_PROVIDER_ROUTING_ABI_VERSION==UINT32_C(193),"ABI");
_Static_assert(WM_PROVIDER_ROUTING_MAX_PROVIDERS==UINT32_C(8),"providers");
_Static_assert(offsetof(wm_provider_routing_certificate,decisions)>
 offsetof(wm_provider_routing_certificate,sealing_identity),"layout");
int main(void){wm_provider_routing_certificate c={0};(void)c;return 0;}
