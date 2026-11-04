#include "worldmodel_hybrid_sequence.h"
#include <stddef.h>
int main(void){static wm_hybrid_sequence_certificate c;return WM_HYBRID_SEQUENCE_ABI_VERSION==65U&&WM_MAX_HYBRID_TRANSITIONS==8U&&sizeof(c.transitions)/sizeof(c.transitions[0])==8U?0:1;}
