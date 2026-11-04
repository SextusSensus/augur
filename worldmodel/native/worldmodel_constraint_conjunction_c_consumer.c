#include "worldmodel_constraint_conjunction.h"
#include <stddef.h>
int main(void){wm_constraint_conjunction_certificate c={0};c.struct_size=(uint32_t)sizeof(c);return WM_CONSTRAINT_CONJUNCTION_ABI_VERSION==49U&&WM_MAX_CONJUNCTIVE_CONSTRAINTS==16U&&offsetof(wm_constraint_conjunction_certificate,constraint_ids)>0U?0:1;}
