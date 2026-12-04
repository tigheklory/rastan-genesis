/* Original arcade $04AE74-$04AF18. Round-3 marker encounter phase controller. */
#include "raw_common.h"

extern void arcade_45248(uint8_t *actor, uint8_t variant, uint8_t subvariant,
                         uint8_t marker, uint16_t base);

/* $046790 clears the low bytes of D0 and D1 and does not reset the slot.
 * $045248 sets parked Y but leaves state +05 and selector +01 alone. */
void arcade_46790(uint8_t *actor, uint8_t marker, uint16_t base)
{
    arcade_45248(actor, 0, 0, marker, base);
}

void arcade_4af0a(uint8_t *actor, uint8_t marker)
{
    arcade_46790(actor, marker, 0x0d06);
    B(actor, 0x38) = 2;
}

void arcade_4ae74(uint8_t *a5)
{
    switch (W(a5, 0x028a)) {
    case 0:
        return;
    case 1:
        W(a5, 0x0214) = 0;
        W(a5, 0x0230) = 0;
        do {
            if (!B(a5, 0x0308 + W(a5, 0x0214) * 0x40))
                ++W(a5, 0x0230);
        } while (++W(a5, 0x0214) < 4);
        if (W(a5, 0x0230) == 4)
            ++W(a5, 0x028a);
        return;
    case 2:
        arcade_4af0a(a5 + 0x0388, 0x73);
        arcade_46790(a5 + 0x03c8, 0x46, 0x0266);
        ++W(a5, 0x028a);
        return;
    case 3:
        /* Any materialized owner in slot $0388 can pass this test. */
        if (!B(a5, 0x038d))
            return;
        arcade_4af0a(a5 + 0x0308, 0x75);
        arcade_4af0a(a5 + 0x0348, 0x74);
        W(a5, 0x02a4) = 0;
        ++W(a5, 0x028a);
        return;
    default:
        W(a5, 0x028a) = 0;
    }
}
