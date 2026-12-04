/* Original arcade $041854-$0418A0. Marker-$45/$6A-$6B/$6C-$6D positioning helper.
 * The Round-3 retire call may change the calling actor's state when it lies in the batch. */
#include "raw_common.h"

extern void arcade_43f52(uint8_t *first_slot);

void arcade_41854(uint8_t *a5, uint8_t *actor)
{
    unsigned x_offset = 8;
    int y_offset = -80;
    if (B(a5, 0x0118) == 3) {
        W(a5, 0x0286) = 4;
        arcade_43f52(a5 + 0x0308);
        W(a5, 0x02a4) = 1;
        W(a5, 0x028a) = 1;
        x_offset = 16;
        y_offset = 16;
    }
    W(actor, 0x16) = W(a5, 0x0216) + x_offset;
    W(actor, 0x1a) = (W(a5, 0x0218) + y_offset) & 0x1ff;
}
