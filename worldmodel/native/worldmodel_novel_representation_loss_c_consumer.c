#include "worldmodel_novel_representation_loss.h"
#include <stddef.h>
int main(void) {
  wm_novel_representation_loss_certificate c = {0};
  c.struct_size = (uint32_t)sizeof(c);
  return WM_NOVEL_REPRESENTATION_LOSS_ABI_VERSION == 40U &&
                 offsetof(wm_novel_representation_loss_certificate, prefixes) >
                     0U
             ? 0
             : 1;
}
