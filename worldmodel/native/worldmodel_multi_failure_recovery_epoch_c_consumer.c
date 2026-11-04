#include "worldmodel_multi_failure_recovery_epoch.h"
#include <stddef.h>
_Static_assert(WM_RECOVERY_EPOCH_ABI_VERSION==UINT32_C(192),"ABI");
_Static_assert(WM_RECOVERY_EPOCH_BOUNDARY_COUNT==UINT32_C(6),"boundaries");
_Static_assert(offsetof(wm_recovery_epoch_certificate,receipts)>
 offsetof(wm_recovery_epoch_certificate,sealing_identity),"layout");
int main(void){wm_recovery_epoch_certificate c={0};(void)c;return 0;}
