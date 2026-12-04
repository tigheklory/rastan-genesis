/* Original arcade $040B66-$040BA8.
 * The update order matters when a later marker retires an earlier slot. */
#include "raw_common.h"

extern void arcade_4096c(uint8_t *actor);
extern void arcade_40baa(uint8_t *actor);
extern void arcade_40b52(uint8_t *actor);

void arcade_40b66(uint8_t *a5)
{
    W(a5, 0x0214) = 0;
    do {
        uint8_t *actor = a5 + 0x02c8 + 0x40 * W(a5, 0x0214);
        if (B(actor, 0)) {
            arcade_4096c(actor);
            if (!B(actor, 3))
                B(actor, 0x20) = 0;
            arcade_40baa(actor);
        }
        arcade_40b52(actor);
    } while (++W(a5, 0x0214) != 9);
}
