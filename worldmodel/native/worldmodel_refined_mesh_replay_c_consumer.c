#include "worldmodel_refined_mesh_replay.h"
#include <stddef.h>
int main(void) {
  wm_refined_mesh_replay_certificate c = {0};
  c.struct_size = (uint32_t)sizeof(c);
  return WM_REFINED_MESH_REPLAY_ABI_VERSION == 38U &&
                 offsetof(wm_refined_mesh_replay_certificate, candidate_cells) >
                     0U
             ? 0
             : 1;
}
