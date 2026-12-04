/* ORIGINAL ARCADE PC: 0x00041DF6 / 0x00041E84. RECONSTRUCTED_FROM_68000.
 * One-slot publish/park slices for the six fixed records and auxiliary pool.
 * Cursor/counter updates and the adjacent ordinary field pool are caller work.
 */
#include "raw_common.h"

extern void arcade_3d054_compose(uint8_t *actor, uint16_t *sat, unsigned budget);

void arcade_41df6_publish_fixed_slot(uint8_t *actor, uint16_t *sat)
{
    if (B(actor, 0)) {
        arcade_3d054_compose(actor, sat, 4);
    } else {
        for (unsigned entry = 0; entry < 4; ++entry)
            sat[4 * entry + 1] = 0x0180;
    }
}

void arcade_41e84_publish_auxiliary_slot(uint8_t *actor, uint16_t *sat)
{
    if (B(actor, 0) && B(actor, 0x36) == 0)
        arcade_3d054_compose(actor, sat, 1);
    else
        sat[1] = 0x0180;
}
