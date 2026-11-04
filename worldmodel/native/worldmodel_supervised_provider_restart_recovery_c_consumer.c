#include "worldmodel_supervised_provider_restart_recovery.h"
#include <stddef.h>
_Static_assert(WM_PROVIDER_RECOVERY_ABI_VERSION==UINT32_C(191),"ABI");
_Static_assert(WM_PROVIDER_RECOVERY_MAX_STATE_BYTES==UINT32_C(256),"state");
_Static_assert(WM_PROVIDER_RECOVERY_MAX_EVENTS==UINT32_C(16),"events");
_Static_assert(offsetof(wm_provider_recovery_certificate,events)>
 offsetof(wm_provider_recovery_certificate,terminal_checkpoint),"layout");
int main(void){wm_provider_recovery_certificate c={0};(void)c;return 0;}
