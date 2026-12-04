/* Original arcade $040E0E-$040E46, state-15 marker-hunter retire display. */
#include "raw_common.h"

extern void arcade_40e8e(uint8_t *actor); /* continuation using the current cursor */

void arcade_40e0e(uint8_t *actor)
{
    if (--B(actor, 9))
        return;
    B(actor, 9) = 6;
    uint8_t step = ++B(actor, 8);
    if (step == 1)
        arc_3a0ec(0x17);
    if (step >= 4) {
        arcade_40e8e(actor);
        return;
    }
    B(actor, 1) = (uint8_t)(0x70 + step);
}
