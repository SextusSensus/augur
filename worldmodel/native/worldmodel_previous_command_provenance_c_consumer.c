#include "worldmodel_previous_command_provenance.h"
int main(void) {
  wm_previous_command_provenance_summary s = {0};
  return WM_PREVIOUS_COMMAND_PROVENANCE_ABI_VERSION == 112U &&
         WM_PREVIOUS_COMMAND_PROVENANCE_ABSTAINED == 2U && sizeof(s) > 0U ? 0 : 1;
}
