/* Original arcade $04AF1A-$04AFAC, R3 scripted hazard controller. */
#include "raw_common.h"

extern void arcade_4092e(uint8_t *actor);
extern void arcade_46790(uint8_t *actor, uint8_t marker, uint16_t base);

static void reset_hunter(uint8_t *actor, uint8_t marker, uint16_t base)
{
    arcade_4092e(actor);
    arcade_46790(actor, marker, base);
}

void arcade_4af1a(uint8_t *a5)
{
    switch (W(a5, 0x0288)) {
    case 0:
        return;
    case 1:
        if (W(a5, 0x10cc) >= 11)
            ++W(a5, 0x0288);
        return;
    case 2:
        reset_hunter(a5 + 0x0348, 0x54, 0x0224);
        reset_hunter(a5 + 0x03c8, 0x6f, 0x09ea);
        ++W(a5, 0x0288);
        return;
    case 3:
        if (!B(a5, 0x03cd))
            return;
        reset_hunter(a5 + 0x0408, 0x70, 0x09ea);
        reset_hunter(a5 + 0x0388, 0x55, 0x0224);
        W(a5, 0x02a4) = 0;
        ++W(a5, 0x0288);
        return;
    default:
        W(a5, 0x0288) = 0;
    }
}
